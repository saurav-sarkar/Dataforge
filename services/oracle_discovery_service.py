"""
Oracle Discovery Orchestrator Service

Coordinates all discovery sub-services:
  - OracleRESTDiscoverer (REST /describe crawling)
  - OracleSOAPDiscoverer (SOAP ServiceCatalog)
  - OracleResourceClassifier (entity classification)
  - OracleDiffEngine (diff against existing repo)

Provides the business logic layer for the discovery API endpoints.
"""

import csv
import io
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from src.models.discovery_models import (
    DiscoveryRun,
    DiscoveryRunResult,
)
from src.models.oracle_fusion_models import (
    OracleFusionEndpoint,
    OracleFusionSchema,
)
from src.models.organization_models import EntityType

from services.oracle_classifier import OracleResourceClassifier
from services.oracle_diff_engine import OracleDiffEngine
from services.oracle_rest_discoverer import OracleRESTDiscoverer, DiscoveredResource
from services.oracle_soap_discoverer import OracleSOAPDiscoverer

logger = logging.getLogger(__name__)


class OracleDiscoveryService:
    """
    Main orchestrator for the Oracle Fusion endpoint discovery workflow.

    Lifecycle:
      1. start_discovery() → creates DiscoveryRun, returns run_id
      2. execute_discovery() → runs the actual discovery (called by Celery)
      3. get_run() / list_runs() → query status
      4. get_results() / get_summary() → view results
      5. review_result() / bulk_review() → approve/reject
      6. commit_discovery() → write approved results to endpoint repo
      7. cancel_discovery() → abort running discovery
    """

    @staticmethod
    def start_discovery(
        db: Session,
        project_id: UUID,
        pod_base_url: str,
        discovery_type: str = "rest",
        rest_version: Optional[str] = None,
        auth_type: str = "BASIC",
        oracle_config_id: Optional[UUID] = None,
        erp_system_id: Optional[UUID] = None,
        max_rps: int = 5,
        max_concurrent: int = 3,
        timeout: int = 120,
        initiated_by: str = "system",
    ) -> DiscoveryRun:
        """Create a new discovery run (pending status)."""
        run = DiscoveryRun(
            project_id=project_id,
            oracle_config_id=oracle_config_id,
            erp_system_id=erp_system_id,
            discovery_type=discovery_type.lower(),
            pod_base_url=pod_base_url,
            rest_version=rest_version,
            auth_type=auth_type,
            max_requests_per_second=max_rps,
            max_concurrent_requests=max_concurrent,
            timeout_seconds=timeout,
            status="pending",
            initiated_by=initiated_by,
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        logger.info(f"Created discovery run {run.id} for project {project_id}")
        return run

    @staticmethod
    async def execute_discovery(
        db: Session,
        run_id: UUID,
        username: Optional[str] = None,
        password: Optional[str] = None,
        token: Optional[str] = None,
    ) -> DiscoveryRun:
        """
        Execute the actual discovery. Called by the Celery worker.

        Steps:
        1. Mark run as in_progress
        2. Run REST discovery (if type is rest or both)
        3. Run SOAP discovery (if type is soap or both)
        4. Classify all discovered resources
        5. Diff against existing repo
        6. Persist results
        7. Update run metrics
        """
        run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
        if not run:
            raise ValueError(f"Discovery run {run_id} not found")

        # Mark as in_progress
        run.status = "in_progress"
        run.started_at = datetime.now(timezone.utc)
        db.commit()

        try:
            all_results = []

            # REST discovery
            if run.discovery_type in ("rest", "both"):
                rest_discoverer = OracleRESTDiscoverer(
                    pod_base_url=run.pod_base_url,
                    rest_version=run.rest_version or "11.13.18.05",
                    auth_type=run.auth_type,
                    username=username,
                    password=password,
                    token=token,
                    max_rps=run.max_requests_per_second,
                    max_concurrent=run.max_concurrent_requests,
                    timeout=run.timeout_seconds,
                )

                async def rest_progress(pct, msg):
                    run.progress_pct = int(pct * 0.7)  # REST = 70% of total
                    run.status_message = msg
                    db.commit()

                rest_resources = await rest_discoverer.discover_all(progress_callback=rest_progress)
                all_results.extend(("REST", r) for r in rest_resources)

                # Persist the auto-detected version back to the run record AND the Oracle config
                if rest_discoverer.detected_version:
                    run.rest_version = rest_discoverer.detected_version
                    # Also save to the Oracle API Config so it's available for URL resolution
                    if run.oracle_config_id:
                        from src.models.oracle_models import OracleAPIConfig
                        config = db.query(OracleAPIConfig).filter(
                            OracleAPIConfig.id == run.oracle_config_id
                        ).first()
                        if config:
                            config.rest_api_version = rest_discoverer.detected_version
                    db.commit()

            # SOAP discovery
            if run.discovery_type in ("soap", "both"):
                soap_discoverer = OracleSOAPDiscoverer(
                    pod_base_url=run.pod_base_url,
                    auth_type=run.auth_type,
                    username=username,
                    password=password,
                    token=token,
                    max_concurrent=run.max_concurrent_requests,
                    timeout=run.timeout_seconds,
                )

                async def soap_progress(pct, msg):
                    run.progress_pct = 70 + int(pct * 0.2)
                    run.status_message = msg
                    db.commit()

                soap_services = await soap_discoverer.discover_all(
                    fetch_operations=True,
                    progress_callback=soap_progress,
                )
                all_results.extend(("SOAP", s) for s in soap_services)

            # Classify and diff
            classifier = OracleResourceClassifier()
            diff_engine = OracleDiffEngine(db)
            diff_engine.load_existing(erp_system_id=run.erp_system_id)

            metrics = {"new": 0, "updated": 0, "unchanged": 0, "deprecated": 0, "errors": 0}

            for protocol, resource in all_results:
                try:
                    if protocol == "REST":
                        result = _process_rest_result(db, run, resource, classifier, diff_engine)
                    else:
                        result = _process_soap_result(db, run, resource)

                    if result:
                        metrics[result.action] = metrics.get(result.action, 0) + 1
                except Exception as e:
                    metrics["errors"] += 1
                    logger.error(f"Error processing {protocol} resource: {e}")

            # Update run metrics
            run.total_resources_found = len(all_results)
            run.new_resources = metrics["new"]
            run.updated_resources = metrics["updated"]
            run.unchanged_resources = metrics["unchanged"]
            run.deprecated_resources = metrics["deprecated"]
            run.errors_count = metrics["errors"]
            run.status = "completed"
            run.progress_pct = 100
            now = datetime.now(timezone.utc)
            run.completed_at = now
            if run.started_at:
                # Normalize both to naive UTC to avoid offset-naive vs offset-aware mismatch
                started = run.started_at.replace(tzinfo=None)
                ended = now.replace(tzinfo=None)
                run.duration_seconds = int((ended - started).total_seconds())
            run.status_message = f"Complete: {len(all_results)} resources found"
            db.commit()

            logger.info(f"Discovery run {run_id} completed: {metrics}")
            return run

        except Exception as e:
            run.status = "failed"
            run.status_message = str(e)
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
            logger.error(f"Discovery run {run_id} failed: {e}")
            raise

    @staticmethod
    def get_run(db: Session, run_id: UUID) -> Optional[DiscoveryRun]:
        """Get a single discovery run by ID."""
        return db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()

    @staticmethod
    def list_runs(
        db: Session,
        project_id: Optional[UUID] = None,
        status: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> tuple:
        """List discovery runs with optional filters. Returns (items, total)."""
        query = db.query(DiscoveryRun)
        if project_id:
            query = query.filter(DiscoveryRun.project_id == project_id)
        if status:
            query = query.filter(DiscoveryRun.status == status)

        total = query.count()
        items = query.order_by(DiscoveryRun.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    @staticmethod
    def get_results(
        db: Session,
        run_id: UUID,
        action: Optional[str] = None,
        review_status: Optional[str] = None,
        skip: int = 0,
        limit: int = 100,
    ) -> tuple:
        """Get results for a discovery run. Returns (items, total)."""
        query = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.discovery_run_id == run_id
        )
        if action:
            query = query.filter(DiscoveryRunResult.action == action)
        if review_status:
            query = query.filter(DiscoveryRunResult.review_status == review_status)

        total = query.count()
        items = query.order_by(DiscoveryRunResult.resource_name).offset(skip).limit(limit).all()
        return items, total

    @staticmethod
    def get_summary(db: Session, run_id: UUID) -> Dict[str, Any]:
        """Get summary statistics for a discovery run."""
        run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
        if not run:
            return {}

        results = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.discovery_run_id == run_id
        ).all()

        review_counts = {"pending": 0, "approved": 0, "rejected": 0, "deferred": 0}
        committed = 0
        for r in results:
            review_counts[r.review_status] = review_counts.get(r.review_status, 0) + 1
            if r.committed:
                committed += 1

        return {
            "run_id": run.id,
            "status": run.status,
            "total_resources_found": run.total_resources_found,
            "new_resources": run.new_resources,
            "updated_resources": run.updated_resources,
            "unchanged_resources": run.unchanged_resources,
            "deprecated_resources": run.deprecated_resources,
            "errors_count": run.errors_count,
            "pending_review": review_counts["pending"],
            "approved": review_counts["approved"],
            "rejected": review_counts["rejected"],
            "deferred": review_counts["deferred"],
            "committed": committed,
            "progress_pct": run.progress_pct,
        }

    @staticmethod
    def review_result(
        db: Session,
        result_id: UUID,
        review_status: str,
        reviewed_by: str = "system",
        review_notes: Optional[str] = None,
        override_entity_code: Optional[str] = None,
        override_entity_name: Optional[str] = None,
        override_module_code: Optional[str] = None,
    ) -> Optional[DiscoveryRunResult]:
        """Review a single discovery result."""
        result = db.query(DiscoveryRunResult).filter(DiscoveryRunResult.id == result_id).first()
        if not result:
            return None

        result.review_status = review_status
        result.reviewed_by = reviewed_by
        result.reviewed_at = datetime.now(timezone.utc)
        result.review_notes = review_notes

        if override_entity_code:
            result.suggested_entity_code = override_entity_code
        if override_entity_name:
            result.suggested_entity_name = override_entity_name
        if override_module_code:
            result.suggested_module_code = override_module_code

        db.commit()
        db.refresh(result)
        return result

    @staticmethod
    def bulk_review(
        db: Session,
        result_ids: List[UUID],
        review_status: str,
        reviewed_by: str = "system",
        review_notes: Optional[str] = None,
    ) -> int:
        """Bulk-review multiple results. Returns count updated."""
        now = datetime.now(timezone.utc)
        count = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.id.in_(result_ids)
        ).update(
            {
                DiscoveryRunResult.review_status: review_status,
                DiscoveryRunResult.reviewed_by: reviewed_by,
                DiscoveryRunResult.reviewed_at: now,
                DiscoveryRunResult.review_notes: review_notes,
            },
            synchronize_session="fetch",
        )
        db.commit()
        return count

    @staticmethod
    def commit_discovery(
        db: Session,
        run_id: UUID,
        commit_new: bool = True,
        commit_updated: bool = True,
        committed_by: str = "system",
    ) -> Dict[str, Any]:
        """
        Commit approved discovery results to the endpoint repository.

        Creates/updates:
        - entity_types (new entities)
        - oracle_fusion_endpoints (new/updated endpoints)
        - oracle_fusion_schemas (extracted schemas)
        """
        # Load the DiscoveryRun so we can propagate project_id / erp_system_id
        run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
        if not run:
            raise ValueError(f"Discovery run {run_id} not found")

        results = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.discovery_run_id == run_id,
            DiscoveryRunResult.review_status == "approved",
            DiscoveryRunResult.committed == False,  # noqa: E712
        ).all()

        stats = {
            "endpoints_created": 0,
            "endpoints_updated": 0,
            "entity_types_created": 0,
            "schemas_created": 0,
            "errors": [],
        }

        now = datetime.now(timezone.utc)

        for result in results:
            try:
                if result.action == "new" and commit_new:
                    _commit_new_result(db, result, run, now)
                    stats["endpoints_created"] += 1
                    if result.committed_entity_type_id:
                        stats["entity_types_created"] += 1
                    if result.discovered_schema:
                        stats["schemas_created"] += 1

                elif result.action == "updated" and commit_updated:
                    _commit_updated_result(db, result, run, now)
                    stats["endpoints_updated"] += 1

                result.committed = True
                result.committed_at = now

            except Exception as e:
                stats["errors"].append(f"{result.resource_name}: {str(e)}")
                logger.error(f"Failed to commit result {result.id}: {e}")

        db.commit()
        stats["run_id"] = run_id
        return stats

    @staticmethod
    def export_results_csv(db: Session, run_id: UUID) -> str:
        """Export all discovery results for a run as a CSV string."""
        results = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.discovery_run_id == run_id
        ).order_by(DiscoveryRunResult.resource_name).all()

        columns = [
            "resource_name", "resource_url", "protocol",
            "suggested_entity_code", "suggested_entity_name",
            "suggested_module_code", "suggested_domain",
            "classification_confidence", "action", "diff_summary",
            "is_breaking_change", "review_status",
        ]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for r in results:
            writer.writerow({col: getattr(r, col, None) for col in columns})
        return buf.getvalue()

    @staticmethod
    def cancel_discovery(db: Session, run_id: UUID) -> Optional[DiscoveryRun]:
        """Cancel a running discovery."""
        run = db.query(DiscoveryRun).filter(DiscoveryRun.id == run_id).first()
        if not run:
            return None
        if run.status not in ("pending", "in_progress"):
            return run

        run.status = "cancelled"
        run.status_message = "Cancelled by user"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run

    @staticmethod
    def get_diff_report(db: Session, run_id: UUID) -> Dict[str, Any]:
        """Generate a diff report for a discovery run."""
        results = db.query(DiscoveryRunResult).filter(
            DiscoveryRunResult.discovery_run_id == run_id
        ).all()

        report = {
            "run_id": run_id,
            "total_diffs": 0,
            "new_resources": [],
            "updated_resources": [],
            "deprecated_resources": [],
            "breaking_changes": [],
        }

        for r in results:
            entry = {
                "id": str(r.id),
                "resource_name": r.resource_name,
                "suggested_entity_code": r.suggested_entity_code,
                "diff_summary": r.diff_summary,
                "diff_details": r.diff_details,
                "review_status": r.review_status,
            }

            if r.action == "new":
                report["new_resources"].append(entry)
            elif r.action == "updated":
                report["updated_resources"].append(entry)
            elif r.action == "deprecated":
                report["deprecated_resources"].append(entry)

            if r.is_breaking_change:
                report["breaking_changes"].append(entry)

            if r.action != "unchanged":
                report["total_diffs"] += 1

        return report


# ──────────────────────────────────────────────────────────────
# Private helpers (module-level for testability)
# ──────────────────────────────────────────────────────────────

def _process_rest_result(
    db: Session,
    run: DiscoveryRun,
    resource: DiscoveredResource,
    classifier: OracleResourceClassifier,
    diff_engine: OracleDiffEngine,
) -> Optional[DiscoveryRunResult]:
    """Process a single REST discovery result."""
    classification = classifier.classify_resource(resource.url, resource.name)

    diff = diff_engine.diff_resource(
        resource_name=resource.name,
        discovered_fields=resource.fields,
        entity_code=classification.entity_code,
    )

    # Truncate to column limits — Oracle has some very long resource names
    def _t(val: Optional[str], maxlen: int) -> Optional[str]:
        return val[:maxlen] if val and len(val) > maxlen else val

    result = DiscoveryRunResult(
        discovery_run_id=run.id,
        resource_name=_t(resource.name, 500),
        resource_url=_t(resource.url, 1000),
        protocol="REST",
        suggested_entity_code=_t(classification.entity_code, 100),
        suggested_entity_name=_t(classification.entity_name, 255),
        suggested_module_code=_t(classification.module_code, 50),
        suggested_domain=_t(classification.domain, 100),
        classification_confidence=classification.confidence,
        action=diff.action,
        diff_summary=diff.summary,
        diff_details={"field_diffs": [
            {
                "field": d.field_name,
                "change": d.change_type,
                "is_breaking": d.is_breaking,
            }
            for d in diff.field_diffs
        ]} if diff.field_diffs else None,
        is_breaking_change=diff.is_breaking_change,
        discovered_schema=resource.schema if resource.schema else None,
        discovered_fields=resource.fields if resource.fields else None,
        discovered_child_resources=resource.child_resources if resource.child_resources else None,
        matched_endpoint_id=diff.matched_endpoint_id,
        matched_entity_type_id=diff.matched_entity_type_id,
        review_status="pending",
    )
    db.add(result)
    db.flush()
    return result


def _process_soap_result(
    db: Session,
    run: DiscoveryRun,
    service,
) -> Optional[DiscoveryRunResult]:
    """Process a single SOAP discovery result."""
    result = DiscoveryRunResult(
        discovery_run_id=run.id,
        resource_name=service.service_name,
        resource_url=service.wsdl_url,
        protocol="SOAP",
        suggested_entity_code=None,
        suggested_entity_name=service.service_name,
        action="new",
        diff_summary=f"SOAP service: {len(service.operations)} operations",
        discovered_schema={"operations": service.operations, "namespace": service.namespace},
        review_status="pending",
    )
    db.add(result)
    db.flush()
    return result


def _classify_fields_from_schema(raw_schema: Dict) -> Dict[str, List[Dict[str, Any]]]:
    """
    Classify /describe attributes into writable (POST), updatable (PATCH),
    and read-only (GET-only) field lists.

    Reuses the same logic as OracleRESTDiscoverer._classify_fields but works
    on a raw schema dict (stored in discovered_schema).
    """
    from services.oracle_rest_discoverer import OracleRESTDiscoverer
    return OracleRESTDiscoverer._classify_fields(raw_schema)


def _normalize_rest_path(url: str) -> str:
    """
    Normalize an Oracle REST URL to a canonical resource path for matching.

    Strips {pod_base_url}, {rest_version}, and concrete version numbers so that
    seeded URLs like '{pod_base_url}/fscmRestApi/resources/{rest_version}/suppliers'
    match discovered URLs like '/fscmRestApi/resources/11.13.18.05/suppliers'.
    """
    import re
    if not url:
        return ""
    path = url.replace("{pod_base_url}", "")
    path = re.sub(r"/resources/\{[^}]+\}", "/resources/*", path)
    path = re.sub(r"/resources/[\d.]+", "/resources/*", path)
    # Normalize {ParamId} placeholders — treat all as the same wildcard
    path = re.sub(r"\{[^}]+\}", "{}", path)
    return path.strip("/").lower()


def _find_seed_duplicates(
    db: Session,
    discovered_url: str,
) -> List[OracleFusionEndpoint]:
    """
    Find existing seed endpoints whose normalized URL matches the discovered one.

    Returns endpoints that are NOT already flagged as discovered, i.e. seed data
    endpoints that overlap with the discovered resource.
    """
    discovered_norm = _normalize_rest_path(discovered_url)
    if not discovered_norm:
        return []

    candidates = db.query(OracleFusionEndpoint).filter(
        OracleFusionEndpoint.is_active == True,  # noqa: E712
    ).all()

    matches = []
    for ep in candidates:
        if ep.is_discovered:
            continue
        ep_norm = _normalize_rest_path(ep.rest_endpoint_url or "")
        if ep_norm and ep_norm == discovered_norm:
            matches.append(ep)
    return matches


def _commit_new_result(
    db: Session,
    result: DiscoveryRunResult,
    run: DiscoveryRun,
    now: datetime,
):
    """Commit a NEW result: create entity type + endpoint + schema.

    If seed endpoints with the same normalized REST path already exist,
    deactivate them to avoid duplicates (discovery supersedes seed data).
    """
    run_id = run.id

    # Create entity type if suggested
    entity_type_id = None
    if result.suggested_entity_code:
        existing_et = db.query(EntityType).filter(
            EntityType.entity_code == result.suggested_entity_code
        ).first()

        if not existing_et:
            et = EntityType(
                entity_code=result.suggested_entity_code,
                entity_name=result.suggested_entity_name or result.resource_name,
                domain=result.suggested_domain,
                category=result.suggested_domain,
                level=1,
                is_standalone=True,
                is_active=True,
                is_system_defined=False,
                is_discovered=True,
                discovery_run_id=run_id,
                oracle_resource_name=result.resource_name,
            )
            db.add(et)
            db.flush()
            entity_type_id = et.id
        else:
            entity_type_id = existing_et.id

    result.committed_entity_type_id = entity_type_id

    # ── Supersede seed duplicates ──────────────────────────────────────
    # Deactivate seed endpoints whose URL matches the discovered resource.
    # This prevents the UI from showing both "Supplier - Create" (seed) and
    # "Suppliers — Create" (discovered) for the same Oracle REST resource.
    seed_dupes = _find_seed_duplicates(db, result.resource_url or "")
    for seed_ep in seed_dupes:
        logger.info(
            f"Discovery superseding seed endpoint: "
            f"{seed_ep.endpoint_code} ({seed_ep.id}) → deactivated"
        )
        seed_ep.is_active = False
        seed_ep.description = (
            f"Superseded by discovery run {run_id} — "
            f"replaced by discovered endpoint"
        )

    # Create endpoint — propagate project_id and erp_system_id from the run
    ep = OracleFusionEndpoint(
        endpoint_code=f"{result.suggested_entity_code}_REST_GET_ALL" if result.suggested_entity_code else f"DISC_{result.resource_name.upper()}",
        endpoint_name=f"{result.suggested_entity_name or result.resource_name} - Get all",
        description=f"Auto-discovered from {result.resource_url}",
        protocol=result.protocol,
        rest_endpoint_url=result.resource_url,
        rest_method="GET",
        entity_type_id=entity_type_id,
        project_id=run.project_id,
        erp_system_id=run.erp_system_id,
        is_active=True,
        is_discovered=True,
        discovery_run_id=run_id,
        discovered_at=now,
        created_by="discovery",
    )
    db.add(ep)
    db.flush()
    result.committed_endpoint_id = ep.id

    # Create schema if available
    if result.discovered_schema:
        # Classify fields from raw /describe response (Phase 1)
        classified = _classify_fields_from_schema(result.discovered_schema)

        schema = OracleFusionSchema(
            endpoint_code=ep.endpoint_code,
            endpoint_url=f"{result.resource_url}/describe",
            protocol=result.protocol,
            extraction_method="DISCOVERY",
            raw_schema=result.discovered_schema,
            fields=result.discovered_fields or [],
            writable_fields=classified["writable"] or None,
            updatable_fields=classified["updatable"] or None,
            read_only_fields=classified["read_only"] or None,
            extraction_success=True,
            schema_version="v1",
            is_latest=True,
            discovery_run_id=run_id,
            created_by="discovery",
        )
        db.add(schema)


def _commit_updated_result(
    db: Session,
    result: DiscoveryRunResult,
    run: DiscoveryRun,
    now: datetime,
):
    """Commit an UPDATED result: update existing endpoint in-place + new schema version.

    Also deactivates any other seed endpoints that share the same normalized URL
    to prevent duplicates (discovery supersedes seed data).
    """
    if result.matched_endpoint_id:
        ep = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == result.matched_endpoint_id
        ).first()
        if ep:
            # Supersede: update the seeded endpoint in-place
            ep.rest_endpoint_url = result.resource_url or ep.rest_endpoint_url
            ep.description = "Updated by discovery"
            ep.is_discovered = True
            ep.discovery_run_id = run.id
            ep.discovered_at = now
            # Backfill project_id / erp_system_id if endpoint was seeded (NULL)
            if not ep.project_id:
                ep.project_id = run.project_id
            if not ep.erp_system_id:
                ep.erp_system_id = run.erp_system_id
            result.committed_endpoint_id = ep.id

            # Deactivate other seed duplicates with same URL (avoid duplicates)
            seed_dupes = _find_seed_duplicates(db, result.resource_url or "")
            for seed_ep in seed_dupes:
                if seed_ep.id == ep.id:
                    continue  # skip the one we just updated
                logger.info(
                    f"Discovery superseding duplicate seed endpoint: "
                    f"{seed_ep.endpoint_code} ({seed_ep.id}) → deactivated"
                )
                seed_ep.is_active = False
                seed_ep.description = (
                    f"Superseded by discovery run {run.id} — "
                    f"replaced by {ep.endpoint_code}"
                )

    if result.discovered_schema and result.matched_endpoint_id:
        ep = db.query(OracleFusionEndpoint).filter(
            OracleFusionEndpoint.id == result.matched_endpoint_id
        ).first()
        if ep:
            # Mark old schemas as not latest
            db.query(OracleFusionSchema).filter(
                OracleFusionSchema.endpoint_code == ep.endpoint_code,
                OracleFusionSchema.is_latest == True,  # noqa: E712
            ).update({OracleFusionSchema.is_latest: False})

            # Compute next schema version dynamically
            existing_count = db.query(OracleFusionSchema).filter(
                OracleFusionSchema.endpoint_code == ep.endpoint_code,
            ).count()
            next_version = f"v{existing_count + 1}"

            # Classify fields from raw /describe response (Phase 1)
            classified = _classify_fields_from_schema(result.discovered_schema)

            schema = OracleFusionSchema(
                endpoint_code=ep.endpoint_code,
                endpoint_url=f"{result.resource_url}/describe",
                protocol=result.protocol,
                extraction_method="DISCOVERY",
                raw_schema=result.discovered_schema,
                fields=result.discovered_fields or [],
                writable_fields=classified["writable"] or None,
                updatable_fields=classified["updatable"] or None,
                read_only_fields=classified["read_only"] or None,
                extraction_success=True,
                schema_version=next_version,
                is_latest=True,
                discovery_run_id=run.id,
                created_by="discovery",
            )
            db.add(schema)
