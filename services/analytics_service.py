"""
Analytics Service
Provides statistical analysis, quality metrics, and trend data
"""
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case
from decimal import Decimal

from src.models.oracle_models import OracleLoadJob, OracleLoadResult
from src.models.reconciliation_models import Reconciliation, ReconciliationDiscrepancy
from src.models.sign_off_models import WorkflowSignOff, SignOffStatus, SignOffStage
from src.models import Project, Wave


class AnalyticsService:
    """Service for analytics and statistics"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Load Statistics
    # ========================================================================
    
    @staticmethod
    def get_load_statistics(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get comprehensive load statistics
        
        Returns:
            Overall success rates, record counts, job counts
        """
        query = db.query(OracleLoadJob)
        
        # Apply filters
        if project_id:
            query = query.filter(OracleLoadJob.project_id == project_id)
        if wave_id:
            query = query.filter(OracleLoadJob.wave_id == wave_id)
        if date_from:
            query = query.filter(OracleLoadJob.submitted_at >= date_from)
        if date_to:
            query = query.filter(OracleLoadJob.submitted_at <= date_to)
        
        # Total jobs
        total_jobs = query.count()
        
        # Jobs by status
        status_counts = db.query(
            OracleLoadJob.status,
            func.count(OracleLoadJob.id)
        ).filter(
            query.whereclause if hasattr(query, 'whereclause') else True
        ).group_by(OracleLoadJob.status).all()
        
        # Record statistics
        total_submitted = query.with_entities(
            func.sum(OracleLoadJob.records_submitted)
        ).scalar() or 0
        
        total_loaded = query.with_entities(
            func.sum(OracleLoadJob.records_loaded)
        ).scalar() or 0
        
        total_failed = query.with_entities(
            func.sum(OracleLoadJob.records_failed)
        ).scalar() or 0
        
        # Success rate
        success_rate = (total_loaded / total_submitted * 100) if total_submitted > 0 else 0
        
        # Average job duration
        avg_duration = query.filter(
            OracleLoadJob.submitted_at.isnot(None),
            OracleLoadJob.completed_at.isnot(None)
        ).with_entities(
            func.avg(
                func.extract('epoch', OracleLoadJob.completed_at - OracleLoadJob.submitted_at)
            )
        ).scalar()
        
        return {
            "total_jobs": total_jobs,
            "jobs_by_status": {status: count for status, count in status_counts},
            "total_records_submitted": int(total_submitted),
            "total_records_loaded": int(total_loaded),
            "total_records_failed": int(total_failed),
            "overall_success_rate": round(float(success_rate), 2),
            "average_job_duration_seconds": int(avg_duration) if avg_duration else 0
        }
    
    # ========================================================================
    # Quality Metrics
    # ========================================================================
    
    @staticmethod
    def get_quality_metrics(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get data quality metrics including reconciliation results
        """
        # Reconciliation metrics
        recon_query = db.query(Reconciliation)
        
        if project_id:
            recon_query = recon_query.filter(Reconciliation.project_id == project_id)
        if wave_id:
            recon_query = recon_query.filter(Reconciliation.wave_id == wave_id)
        if date_from:
            recon_query = recon_query.filter(Reconciliation.created_at >= date_from)
        if date_to:
            recon_query = recon_query.filter(Reconciliation.created_at <= date_to)
        
        total_reconciliations = recon_query.count()
        
        # Average match percentage
        avg_match = recon_query.with_entities(
            func.avg(Reconciliation.match_percentage)
        ).scalar() or 0
        
        # Approved vs rejected
        approved_count = recon_query.filter(Reconciliation.approved == True).count()
        rejected_count = recon_query.filter(Reconciliation.rejected == True).count()
        
        # Discrepancy statistics
        total_discrepancies = db.query(
            func.count(ReconciliationDiscrepancy.id)
        ).join(Reconciliation).filter(
            recon_query.whereclause if hasattr(recon_query, 'whereclause') else True
        ).scalar()
        
        # Discrepancies by type
        discrepancy_types = db.query(
            ReconciliationDiscrepancy.discrepancy_type,
            func.count(ReconciliationDiscrepancy.id)
        ).join(Reconciliation).filter(
            recon_query.whereclause if hasattr(recon_query, 'whereclause') else True
        ).group_by(ReconciliationDiscrepancy.discrepancy_type).all()
        
        # Discrepancies by severity
        discrepancy_severity = db.query(
            ReconciliationDiscrepancy.severity,
            func.count(ReconciliationDiscrepancy.id)
        ).join(Reconciliation).filter(
            recon_query.whereclause if hasattr(recon_query, 'whereclause') else True
        ).group_by(ReconciliationDiscrepancy.severity).all()
        
        return {
            "total_reconciliations": total_reconciliations,
            "average_match_percentage": round(float(avg_match), 2),
            "approved_reconciliations": approved_count,
            "rejected_reconciliations": rejected_count,
            "approval_rate": round((approved_count / total_reconciliations * 100), 2) if total_reconciliations > 0 else 0,
            "total_discrepancies": total_discrepancies,
            "discrepancies_by_type": {dtype: count for dtype, count in discrepancy_types},
            "discrepancies_by_severity": {sev: count for sev, count in discrepancy_severity}
        }
    
    # ========================================================================
    # Performance Analytics
    # ========================================================================
    
    @staticmethod
    def get_performance_analytics(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Get performance metrics (throughput, duration, efficiency)
        """
        query = db.query(OracleLoadJob).filter(OracleLoadJob.status == "COMPLETED")
        
        if project_id:
            query = query.filter(OracleLoadJob.project_id == project_id)
        if wave_id:
            query = query.filter(OracleLoadJob.wave_id == wave_id)
        if date_from:
            query = query.filter(OracleLoadJob.submitted_at >= date_from)
        if date_to:
            query = query.filter(OracleLoadJob.submitted_at <= date_to)
        
        completed_jobs = query.count()
        
        # Calculate durations
        jobs_with_duration = query.filter(
            OracleLoadJob.submitted_at.isnot(None),
            OracleLoadJob.completed_at.isnot(None)
        ).all()
        
        if not jobs_with_duration:
            return {
                "completed_jobs": 0,
                "average_duration_seconds": 0,
                "min_duration_seconds": 0,
                "max_duration_seconds": 0,
                "average_throughput_records_per_second": 0
            }
        
        durations = []
        throughputs = []
        
        for job in jobs_with_duration:
            duration = (job.completed_at - job.submitted_at).total_seconds()
            durations.append(duration)
            
            if duration > 0 and job.records_submitted:
                throughput = job.records_submitted / duration
                throughputs.append(throughput)
        
        avg_duration = sum(durations) / len(durations) if durations else 0
        min_duration = min(durations) if durations else 0
        max_duration = max(durations) if durations else 0
        avg_throughput = sum(throughputs) / len(throughputs) if throughputs else 0
        
        return {
            "completed_jobs": completed_jobs,
            "average_duration_seconds": round(avg_duration, 2),
            "min_duration_seconds": round(min_duration, 2),
            "max_duration_seconds": round(max_duration, 2),
            "average_throughput_records_per_second": round(avg_throughput, 2)
        }
    
    # ========================================================================
    # Historical Trends
    # ========================================================================
    
    @staticmethod
    def get_trends(
        db: Session,
        metric: str,
        grouping: str = "daily",
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        days_back: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get historical trends
        
        Args:
            metric: success_rate, throughput, error_rate
            grouping: daily, weekly, monthly
            days_back: Number of days to look back
        """
        date_from = datetime.utcnow() - timedelta(days=days_back)
        
        query = db.query(OracleLoadJob).filter(
            OracleLoadJob.submitted_at >= date_from
        )
        
        if project_id:
            query = query.filter(OracleLoadJob.project_id == project_id)
        if wave_id:
            query = query.filter(OracleLoadJob.wave_id == wave_id)
        
        # Group by date
        if grouping == "daily":
            date_trunc = func.date_trunc('day', OracleLoadJob.submitted_at)
        elif grouping == "weekly":
            date_trunc = func.date_trunc('week', OracleLoadJob.submitted_at)
        else:  # monthly
            date_trunc = func.date_trunc('month', OracleLoadJob.submitted_at)
        
        # Get data grouped by date
        trend_data = db.query(
            date_trunc.label('date'),
            func.count(OracleLoadJob.id).label('job_count'),
            func.sum(OracleLoadJob.records_submitted).label('total_submitted'),
            func.sum(OracleLoadJob.records_loaded).label('total_loaded'),
            func.sum(OracleLoadJob.records_failed).label('total_failed')
        ).filter(
            query.whereclause if hasattr(query, 'whereclause') else True
        ).group_by(date_trunc).order_by(date_trunc).all()
        
        results = []
        for row in trend_data:
            total_submitted = int(row.total_submitted or 0)
            total_loaded = int(row.total_loaded or 0)
            total_failed = int(row.total_failed or 0)
            
            success_rate = (total_loaded / total_submitted * 100) if total_submitted > 0 else 0
            error_rate = (total_failed / total_submitted * 100) if total_submitted > 0 else 0
            
            results.append({
                "date": row.date.isoformat() if row.date else None,
                "job_count": row.job_count,
                "total_submitted": total_submitted,
                "total_loaded": total_loaded,
                "total_failed": total_failed,
                "success_rate": round(success_rate, 2),
                "error_rate": round(error_rate, 2)
            })
        
        return results
    
    # ========================================================================
    # Executive Dashboard
    # ========================================================================
    
    @staticmethod
    def get_executive_dashboard(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Get executive-level dashboard with KPIs
        """
        # Load statistics
        load_stats = AnalyticsService.get_load_statistics(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Quality metrics
        quality_metrics = AnalyticsService.get_quality_metrics(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Performance metrics
        performance = AnalyticsService.get_performance_analytics(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Sign-off progress
        sign_off_query = db.query(WorkflowSignOff)
        if project_id:
            sign_off_query = sign_off_query.filter(SignOff.project_id == project_id)
        if wave_id:
            sign_off_query = sign_off_query.filter(SignOff.wave_id == wave_id)
        
        total_sign_offs = sign_off_query.count()
        approved_sign_offs = sign_off_query.filter(SignOff.status == SignOffStatus.APPROVED).count()
        pending_sign_offs = sign_off_query.filter(SignOff.status == SignOffStatus.PENDING).count()
        
        # Sign-offs by stage
        sign_offs_by_stage = db.query(
            SignOff.stage,
            SignOff.status,
            func.count(SignOff.id)
        ).filter(
            sign_off_query.whereclause if hasattr(sign_off_query, 'whereclause') else True
        ).group_by(SignOff.stage, SignOff.status).all()
        
        return {
            "summary": {
                "total_jobs": load_stats["total_jobs"],
                "total_records_loaded": load_stats["total_records_loaded"],
                "overall_success_rate": load_stats["overall_success_rate"],
                "average_match_percentage": quality_metrics["average_match_percentage"],
                "approval_rate": quality_metrics["approval_rate"]
            },
            "load_statistics": load_stats,
            "quality_metrics": quality_metrics,
            "performance_metrics": performance,
            "sign_off_progress": {
                "total_sign_offs": total_sign_offs,
                "approved": approved_sign_offs,
                "pending": pending_sign_offs,
                "by_stage": [
                    {
                        "stage": stage.value,
                        "status": status.value,
                        "count": count
                    }
                    for stage, status, count in sign_offs_by_stage
                ]
            }
        }
    
    # ========================================================================
    # Load History Analytics
    # ========================================================================
    
    @staticmethod
    def get_load_history(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Get detailed load history with key metrics
        """
        query = db.query(OracleLoadJob)
        
        if project_id:
            query = query.filter(OracleLoadJob.project_id == project_id)
        if wave_id:
            query = query.filter(OracleLoadJob.wave_id == wave_id)
        
        jobs = query.order_by(
            OracleLoadJob.submitted_at.desc()
        ).limit(limit).all()
        
        history = []
        for job in jobs:
            # Get reconciliation for this job
            recon = db.query(Reconciliation).filter(
                Reconciliation.load_job_id == job.id
            ).first()
            
            # Get sign-off for this job
            sign_off = db.query(WorkflowSignOff).filter(
                SignOff.load_job_id == job.id
            ).first()
            
            duration = None
            if job.submitted_at and job.completed_at:
                duration = int((job.completed_at - job.submitted_at).total_seconds())
            
            success_rate = 0
            if job.records_submitted and job.records_submitted > 0:
                success_rate = (job.records_loaded / job.records_submitted * 100) if job.records_loaded else 0
            
            history.append({
                "job_id": job.id,
                "job_name": job.job_name,
                "status": job.status,
                "submitted_at": job.submitted_at.isoformat() if job.submitted_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
                "duration_seconds": duration,
                "records_submitted": job.records_submitted,
                "records_loaded": job.records_loaded,
                "records_failed": job.records_failed,
                "success_rate": round(success_rate, 2),
                "reconciliation_status": recon.status.value if recon else None,
                "reconciliation_match": float(recon.match_percentage) if recon and recon.match_percentage else None,
                "sign_off_status": sign_off.status.value if sign_off else None,
                "sign_off_stage": sign_off.stage.value if sign_off else None
            })
        
        return history
