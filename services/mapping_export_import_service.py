"""
Mapping Export/Import Service

Provides Excel/CSV export of source-to-load mappings and field mapping details,
and import of reviewed mapping files back into the system.

File Location: services/mapping_export_import_service.py
"""
import csv
import json
from io import BytesIO, StringIO
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from sqlalchemy.orm import Session

from src.models.table_registry_clientdata_models import (
    SourceToLoadMapping,
    FieldMappingDetail,
    SourceTableDefinition,
    LoadTableDefinition,
    ReferenceTableDefinition,
)


# ── Column definitions for export ──────────────────────────────────────────

FIELD_EXPORT_COLUMNS = [
    ("target_field_name", "Target Field"),
    ("target_field_type", "Target Type"),
    ("is_required", "Required"),
    ("mapping_type", "Mapping Type"),
    ("source_field_name", "Source Field"),
    ("source_fields", "Source Fields (JSON)"),
    ("constant_value", "Constant Value"),
    ("default_value", "Default Value"),
    ("reference_table_name", "Reference Table"),
    ("lookup_config", "Lookup Config (JSON)"),
    ("transformation_rule", "Transform Rule (JSON)"),
    ("is_mapped", "Mapped"),
    ("ai_suggested", "AI Suggested"),
    ("ai_confidence", "AI Confidence"),
    ("ai_reasoning", "AI Reasoning"),
]


class MappingExportImportService:
    """Export and import mapping definitions as Excel or CSV."""

    def __init__(self, clientdata_db: Session):
        self.db = clientdata_db

    # ════════════════════════════════════════════════════════════════════════
    # EXPORT
    # ════════════════════════════════════════════════════════════════════════

    def export_excel(self, mapping_id: UUID) -> tuple[BytesIO, str]:
        """Export mapping as an Excel workbook. Returns (BytesIO, filename)."""
        mapping, fields, ref_names = self._load_mapping_data(mapping_id)

        wb = Workbook()

        # ── Sheet 1: Summary ──
        ws_summary = wb.active
        ws_summary.title = "Mapping Summary"
        self._write_summary_sheet(ws_summary, mapping)

        # ── Sheet 2: Field Mappings ──
        ws_fields = wb.create_sheet("Field Mappings")
        self._write_field_mappings_sheet(ws_fields, fields, ref_names)

        # ── Sheet 3: Source Table Columns ──
        if mapping.source_table and mapping.source_table.column_definitions:
            ws_src = wb.create_sheet("Source Columns")
            self._write_columns_sheet(ws_src, mapping.source_table.column_definitions)

        # ── Sheet 4: Additional Sources ──
        additional_ids = mapping.additional_source_table_ids or []
        if additional_ids:
            ws_add = wb.create_sheet("Additional Source Columns")
            row_num = 1
            for src_id in additional_ids:
                src_table = self.db.query(SourceTableDefinition).filter(
                    SourceTableDefinition.id == src_id
                ).first()
                if src_table and src_table.column_definitions:
                    ws_add.cell(row=row_num, column=1, value=f"Table: {src_table.display_name or src_table.table_name}")
                    ws_add.cell(row=row_num, column=1).font = Font(bold=True, size=11)
                    row_num += 1
                    row_num = self._write_columns_sheet(ws_add, src_table.column_definitions, start_row=row_num)
                    row_num += 1  # blank separator row

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)

        safe_name = mapping.mapping_name.replace(" ", "_")[:50]
        filename = f"mapping_{safe_name}_{datetime.utcnow().strftime('%Y%m%d')}.xlsx"
        return buf, filename

    def export_csv(self, mapping_id: UUID) -> tuple[StringIO, str]:
        """Export field mappings as CSV. Returns (StringIO, filename)."""
        mapping, fields, ref_names = self._load_mapping_data(mapping_id)

        buf = StringIO()
        writer = csv.writer(buf)

        # Header row
        writer.writerow([col[1] for col in FIELD_EXPORT_COLUMNS])

        # Data rows
        for f in fields:
            writer.writerow(self._field_to_row(f, ref_names))

        buf.seek(0)
        safe_name = mapping.mapping_name.replace(" ", "_")[:50]
        filename = f"mapping_{safe_name}_{datetime.utcnow().strftime('%Y%m%d')}.csv"
        return buf, filename

    # ════════════════════════════════════════════════════════════════════════
    # IMPORT
    # ════════════════════════════════════════════════════════════════════════

    def import_file(self, mapping_id: UUID, file_content: bytes, filename: str) -> dict:
        """
        Import field mappings from Excel or CSV.
        Matches by target_field_name and updates mapping type, source, config.
        Returns summary: {matched, updated, skipped, errors}.
        """
        mapping = self.db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id,
            SourceToLoadMapping.is_active.is_(True),
        ).first()
        if not mapping:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mapping not found")

        if mapping.mapping_status == "locked":
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Mapping is locked")

        # Parse import rows
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext == "xlsx":
            rows = self._parse_excel_import(file_content)
        elif ext == "csv":
            rows = self._parse_csv_import(file_content)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file type: .{ext}. Use .xlsx or .csv",
            )

        # Build reference table name→id lookup
        ref_tables = self.db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.is_active.is_(True)
        ).all()
        ref_name_to_id = {}
        for rt in ref_tables:
            ref_name_to_id[rt.table_name.lower()] = rt.id
            if rt.display_name:
                ref_name_to_id[rt.display_name.lower()] = rt.id

        # Load existing field mappings
        existing_fields = self.db.query(FieldMappingDetail).filter(
            FieldMappingDetail.table_mapping_id == mapping_id
        ).all()
        field_by_target = {f.target_field_name.lower(): f for f in existing_fields}

        matched = 0
        updated = 0
        skipped = 0
        errors = []

        for i, row in enumerate(rows, start=2):
            target_name = (row.get("target_field_name") or row.get("Target Field") or "").strip()
            if not target_name:
                skipped += 1
                continue

            field = field_by_target.get(target_name.lower())
            if not field:
                errors.append(f"Row {i}: target field '{target_name}' not found in mapping")
                skipped += 1
                continue

            matched += 1
            changed = False

            # Update mapping type
            mapping_type = (row.get("mapping_type") or row.get("Mapping Type") or "").strip().lower()
            if mapping_type and mapping_type in (
                "direct", "transform", "constant", "lookup",
                "concatenate", "conditional", "expression", "unmapped",
            ):
                if field.mapping_type != mapping_type:
                    field.mapping_type = mapping_type
                    changed = True

            # Update source field
            source_field = (row.get("source_field_name") or row.get("Source Field") or "").strip()
            if source_field != (field.source_field_name or ""):
                field.source_field_name = source_field or None
                changed = True

            # Update constant value
            const_val = (row.get("constant_value") or row.get("Constant Value") or "").strip()
            if const_val != (field.constant_value or ""):
                field.constant_value = const_val or None
                changed = True

            # Update default value
            default_val = (row.get("default_value") or row.get("Default Value") or "").strip()
            if default_val != (field.default_value or ""):
                field.default_value = default_val or None
                changed = True

            # Update source_fields (JSON)
            source_fields_str = (row.get("source_fields") or row.get("Source Fields (JSON)") or "").strip()
            if source_fields_str:
                try:
                    field.source_fields = json.loads(source_fields_str)
                    changed = True
                except json.JSONDecodeError:
                    errors.append(f"Row {i}: invalid JSON in Source Fields")

            # Update lookup_config (JSON)
            lookup_str = (row.get("lookup_config") or row.get("Lookup Config (JSON)") or "").strip()
            if lookup_str:
                try:
                    field.lookup_config = json.loads(lookup_str)
                    changed = True
                except json.JSONDecodeError:
                    errors.append(f"Row {i}: invalid JSON in Lookup Config")

            # Update transformation_rule (JSON)
            transform_str = (row.get("transformation_rule") or row.get("Transform Rule (JSON)") or "").strip()
            if transform_str:
                try:
                    field.transformation_rule = json.loads(transform_str)
                    changed = True
                except json.JSONDecodeError:
                    errors.append(f"Row {i}: invalid JSON in Transform Rule")

            # Update reference table by name
            ref_name = (row.get("reference_table_name") or row.get("Reference Table") or "").strip()
            if ref_name:
                ref_id = ref_name_to_id.get(ref_name.lower())
                if ref_id:
                    if field.reference_table_id != ref_id:
                        field.reference_table_id = ref_id
                        changed = True
                else:
                    errors.append(f"Row {i}: reference table '{ref_name}' not found")

            # Update mapped status
            if changed:
                is_mapped = field.mapping_type not in ("unmapped", "")
                if field.source_field_name or field.constant_value or field.source_fields:
                    is_mapped = True
                field.is_mapped = is_mapped
                updated += 1

        # Update mapping-level counts
        if updated > 0:
            all_fields = self.db.query(FieldMappingDetail).filter(
                FieldMappingDetail.table_mapping_id == mapping_id
            ).all()
            mapped_count = sum(1 for f in all_fields if f.is_mapped)
            mapping.mapped_fields_count = mapped_count
            mapping.total_target_fields = len(all_fields)
            mapping.mapping_percentage = (
                round(mapped_count * 100 / len(all_fields)) if all_fields else 0
            )

        self.db.commit()

        return {
            "success": True,
            "mapping_id": str(mapping_id),
            "matched": matched,
            "updated": updated,
            "skipped": skipped,
            "errors": errors,
            "total_rows": len(rows),
        }

    # ════════════════════════════════════════════════════════════════════════
    # MULTI-SOURCE: Add/Remove additional source tables
    # ════════════════════════════════════════════════════════════════════════

    def add_source_table(self, mapping_id: UUID, source_table_id: UUID) -> dict:
        """Add an additional source table to a mapping."""
        mapping = self._get_mapping(mapping_id)
        source_table = self.db.query(SourceTableDefinition).filter(
            SourceTableDefinition.id == source_table_id,
            SourceTableDefinition.is_active.is_(True),
        ).first()
        if not source_table:
            raise HTTPException(status_code=404, detail="Source table not found")

        current = list(mapping.additional_source_table_ids or [])
        str_id = str(source_table_id)
        if str_id in current:
            raise HTTPException(status_code=409, detail="Source table already added")
        if str(mapping.source_table_id) == str_id:
            raise HTTPException(status_code=409, detail="This is already the primary source table")

        current.append(str_id)
        mapping.additional_source_table_ids = current
        self.db.commit()

        return {
            "success": True,
            "mapping_id": str(mapping_id),
            "additional_source_table_ids": current,
        }

    def remove_source_table(self, mapping_id: UUID, source_table_id: UUID) -> dict:
        """Remove an additional source table from a mapping."""
        mapping = self._get_mapping(mapping_id)
        current = list(mapping.additional_source_table_ids or [])
        str_id = str(source_table_id)
        if str_id not in current:
            raise HTTPException(status_code=404, detail="Source table not in additional sources")

        current.remove(str_id)
        mapping.additional_source_table_ids = current
        self.db.commit()

        return {
            "success": True,
            "mapping_id": str(mapping_id),
            "additional_source_table_ids": current,
        }

    def get_additional_source_tables(self, mapping_id: UUID) -> list[dict]:
        """Get additional source tables for a mapping with column info."""
        mapping = self._get_mapping(mapping_id)
        result = []
        for str_id in (mapping.additional_source_table_ids or []):
            table = self.db.query(SourceTableDefinition).filter(
                SourceTableDefinition.id == str_id,
            ).first()
            if table:
                result.append({
                    "id": str(table.id),
                    "table_name": table.table_name,
                    "display_name": table.display_name,
                    "row_count": table.row_count,
                    "total_columns": table.total_columns,
                    "column_definitions": table.column_definitions,
                })
        return result

    # ════════════════════════════════════════════════════════════════════════
    # MULTI-REFERENCE: Add/Remove mapping-level reference tables
    # ════════════════════════════════════════════════════════════════════════

    def add_reference_table(self, mapping_id: UUID, reference_table_id: UUID) -> dict:
        """Associate a reference table with this mapping."""
        mapping = self._get_mapping(mapping_id)
        ref_table = self.db.query(ReferenceTableDefinition).filter(
            ReferenceTableDefinition.id == reference_table_id,
            ReferenceTableDefinition.is_active.is_(True),
        ).first()
        if not ref_table:
            raise HTTPException(status_code=404, detail="Reference table not found")

        current = list(mapping.reference_table_ids or [])
        str_id = str(reference_table_id)
        if str_id in current:
            raise HTTPException(status_code=409, detail="Reference table already associated")

        current.append(str_id)
        mapping.reference_table_ids = current
        self.db.commit()

        return {
            "success": True,
            "mapping_id": str(mapping_id),
            "reference_table_ids": current,
        }

    def remove_reference_table(self, mapping_id: UUID, reference_table_id: UUID) -> dict:
        """Remove a reference table association from a mapping."""
        mapping = self._get_mapping(mapping_id)
        current = list(mapping.reference_table_ids or [])
        str_id = str(reference_table_id)
        if str_id not in current:
            raise HTTPException(status_code=404, detail="Reference table not associated")

        current.remove(str_id)
        mapping.reference_table_ids = current
        self.db.commit()

        return {
            "success": True,
            "mapping_id": str(mapping_id),
            "reference_table_ids": current,
        }

    def get_mapping_reference_tables(self, mapping_id: UUID) -> list[dict]:
        """Get reference tables explicitly associated with this mapping."""
        mapping = self._get_mapping(mapping_id)
        result = []
        for str_id in (mapping.reference_table_ids or []):
            table = self.db.query(ReferenceTableDefinition).filter(
                ReferenceTableDefinition.id == str_id,
            ).first()
            if table:
                result.append({
                    "id": str(table.id),
                    "table_name": table.table_name,
                    "display_name": table.display_name,
                    "reference_type": table.reference_type,
                    "column_definitions": table.column_definitions,
                    "key_columns": table.key_columns,
                    "row_count": table.row_count,
                })
        return result

    # ════════════════════════════════════════════════════════════════════════
    # PRIVATE HELPERS
    # ════════════════════════════════════════════════════════════════════════

    def _get_mapping(self, mapping_id: UUID) -> SourceToLoadMapping:
        mapping = self.db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id,
            SourceToLoadMapping.is_active.is_(True),
        ).first()
        if not mapping:
            raise HTTPException(status_code=404, detail="Mapping not found")
        return mapping

    def _load_mapping_data(self, mapping_id: UUID):
        """Load mapping, field details, and reference table names."""
        mapping = self.db.query(SourceToLoadMapping).filter(
            SourceToLoadMapping.id == mapping_id,
            SourceToLoadMapping.is_active.is_(True),
        ).first()
        if not mapping:
            raise HTTPException(status_code=404, detail="Mapping not found")

        fields = self.db.query(FieldMappingDetail).filter(
            FieldMappingDetail.table_mapping_id == mapping_id
        ).order_by(FieldMappingDetail.target_field_name).all()

        # Build reference table id→name map
        ref_ids = {f.reference_table_id for f in fields if f.reference_table_id}
        ref_names = {}
        if ref_ids:
            refs = self.db.query(ReferenceTableDefinition).filter(
                ReferenceTableDefinition.id.in_(ref_ids)
            ).all()
            ref_names = {
                rt.id: rt.display_name or rt.table_name for rt in refs
            }

        return mapping, fields, ref_names

    def _field_to_row(self, f: FieldMappingDetail, ref_names: dict) -> list:
        """Convert a FieldMappingDetail to a flat export row."""
        return [
            f.target_field_name,
            f.target_field_type,
            "Yes" if f.is_required else "No",
            f.mapping_type,
            f.source_field_name or "",
            json.dumps(f.source_fields) if f.source_fields else "",
            f.constant_value or "",
            f.default_value or "",
            ref_names.get(f.reference_table_id, "") if f.reference_table_id else "",
            json.dumps(f.lookup_config) if f.lookup_config else "",
            json.dumps(f.transformation_rule) if f.transformation_rule else "",
            "Yes" if f.is_mapped else "No",
            "Yes" if f.ai_suggested else "No",
            str(f.ai_confidence) if f.ai_confidence is not None else "",
            f.ai_reasoning or "",
        ]

    def _write_summary_sheet(self, ws, mapping: SourceToLoadMapping):
        """Write mapping summary to a worksheet."""
        header_font = Font(bold=True, size=12)
        label_font = Font(bold=True)

        ws.column_dimensions["A"].width = 25
        ws.column_dimensions["B"].width = 60

        ws.cell(row=1, column=1, value="Mapping Export Summary").font = Font(bold=True, size=14)
        ws.cell(row=2, column=1, value=f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")

        rows = [
            ("Mapping Name", mapping.mapping_name),
            ("Mapping ID", str(mapping.id)),
            ("Status", mapping.mapping_status),
            ("Description", mapping.description or ""),
            ("Source Table", mapping.source_table.display_name or mapping.source_table.table_name if mapping.source_table else ""),
            ("Load Table", mapping.load_table.display_name or mapping.load_table.table_name if mapping.load_table else ""),
            ("Total Fields", mapping.total_target_fields),
            ("Mapped Fields", mapping.mapped_fields_count),
            ("Mapping %", f"{mapping.mapping_percentage}%"),
            ("Version", mapping.current_version_number),
            ("Created By", mapping.created_by or ""),
            ("Created At", str(mapping.created_at) if mapping.created_at else ""),
        ]

        for i, (label, value) in enumerate(rows, start=4):
            ws.cell(row=i, column=1, value=label).font = label_font
            ws.cell(row=i, column=2, value=str(value))

    def _write_field_mappings_sheet(self, ws, fields: list, ref_names: dict):
        """Write field mappings to a worksheet with styled headers."""
        header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=10)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Headers
        for col_idx, (_, header) in enumerate(FIELD_EXPORT_COLUMNS, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center")
            cell.border = thin_border

        # Data
        for row_idx, f in enumerate(fields, start=2):
            row_data = self._field_to_row(f, ref_names)
            for col_idx, val in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx, value=val)
                cell.border = thin_border

                # Color unmapped rows light red
                if f.mapping_type == "unmapped" and f.is_required:
                    cell.fill = PatternFill(start_color="FFF0F0", end_color="FFF0F0", fill_type="solid")

        # Auto-fit column widths
        for col_idx in range(1, len(FIELD_EXPORT_COLUMNS) + 1):
            max_len = max(
                len(str(ws.cell(row=r, column=col_idx).value or ""))
                for r in range(1, len(fields) + 2)
            )
            ws.column_dimensions[ws.cell(row=1, column=col_idx).column_letter].width = min(max_len + 3, 50)

        # Freeze top row
        ws.freeze_panes = "A2"
        # Auto-filter
        ws.auto_filter.ref = f"A1:{ws.cell(row=1, column=len(FIELD_EXPORT_COLUMNS)).column_letter}{len(fields) + 1}"

    def _write_columns_sheet(self, ws, column_defs, start_row: int = 1) -> int:
        """Write column definitions to a worksheet. Returns next available row."""
        headers = ["Column Name", "Data Type", "Nullable", "Description"]
        header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF")

        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=start_row, column=col_idx, value=h)
            cell.font = header_font
            cell.fill = header_fill

        cols = column_defs if isinstance(column_defs, list) else []
        for row_idx, col in enumerate(cols, start=start_row + 1):
            name = col.get("name") or col.get("column_name", "")
            ws.cell(row=row_idx, column=1, value=name)
            ws.cell(row=row_idx, column=2, value=col.get("data_type") or col.get("type", ""))
            ws.cell(row=row_idx, column=3, value="Yes" if col.get("is_nullable", col.get("nullable", True)) else "No")
            ws.cell(row=row_idx, column=4, value=col.get("description", ""))

        return start_row + len(cols) + 1

    def _parse_excel_import(self, content: bytes) -> list[dict]:
        """Parse Excel file and return list of row dicts."""
        wb = load_workbook(BytesIO(content), read_only=True, data_only=True)

        # Try "Field Mappings" sheet first, then first sheet
        if "Field Mappings" in wb.sheetnames:
            ws = wb["Field Mappings"]
        else:
            ws = wb.active

        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []

        headers = [str(h or "").strip() for h in rows[0]]
        result = []
        for row in rows[1:]:
            row_dict = {}
            for i, val in enumerate(row):
                if i < len(headers) and headers[i]:
                    row_dict[headers[i]] = str(val) if val is not None else ""
            if any(v.strip() for v in row_dict.values()):
                result.append(row_dict)

        wb.close()
        return result

    def _parse_csv_import(self, content: bytes) -> list[dict]:
        """Parse CSV file and return list of row dicts."""
        text = content.decode("utf-8-sig")
        reader = csv.DictReader(StringIO(text))
        return [row for row in reader]
