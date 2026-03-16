"""
Reporting Service
Report generation and export capabilities (CSV, Excel, JSON)
"""
from typing import Dict, Any, List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
import io
import json
import csv

from src.models.oracle_models import OracleLoadJob, OracleLoadResult
from src.models.reconciliation_models import Reconciliation, ReconciliationDiscrepancy
from src.models.sign_off_models import WorkflowSignOff
from services.analytics_service import AnalyticsService


class ReportingService:
    """Service for report generation and exports"""
    
    def __init__(self, db: Session):
        self.db = db
    
    # ========================================================================
    # Export Load Data
    # ========================================================================
    
    @staticmethod
    def export_load_data_csv(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> str:
        """
        Export load job data as CSV
        
        Returns CSV string
        """
        query = db.query(OracleLoadJob)
        
        if project_id:
            query = query.filter(OracleLoadJob.project_id == project_id)
        if wave_id:
            query = query.filter(OracleLoadJob.wave_id == wave_id)
        if date_from:
            query = query.filter(OracleLoadJob.submitted_at >= date_from)
        if date_to:
            query = query.filter(OracleLoadJob.submitted_at <= date_to)
        
        jobs = query.order_by(OracleLoadJob.submitted_at.desc()).all()
        
        # Create CSV
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'Job ID',
            'Job Name',
            'Status',
            'Submitted At',
            'Completed At',
            'Duration (seconds)',
            'Records Submitted',
            'Records Loaded',
            'Records Failed',
            'Success Rate (%)',
            'Project ID',
            'Wave ID'
        ])
        
        writer.writeheader()
        
        for job in jobs:
            duration = None
            if job.submitted_at and job.completed_at:
                duration = int((job.completed_at - job.submitted_at).total_seconds())
            
            success_rate = 0
            if job.records_submitted and job.records_submitted > 0:
                success_rate = round((job.records_loaded / job.records_submitted * 100), 2) if job.records_loaded else 0
            
            writer.writerow({
                'Job ID': str(job.id),
                'Job Name': job.job_name,
                'Status': job.status,
                'Submitted At': job.submitted_at.isoformat() if job.submitted_at else '',
                'Completed At': job.completed_at.isoformat() if job.completed_at else '',
                'Duration (seconds)': duration or '',
                'Records Submitted': job.records_submitted or 0,
                'Records Loaded': job.records_loaded or 0,
                'Records Failed': job.records_failed or 0,
                'Success Rate (%)': success_rate,
                'Project ID': str(job.project_id) if job.project_id else '',
                'Wave ID': str(job.wave_id) if job.wave_id else ''
            })
        
        return output.getvalue()
    
    @staticmethod
    def export_load_data_json(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Export load job data as JSON
        
        Returns structured JSON
        """
        history = AnalyticsService.get_load_history(
            db=db,
            project_id=project_id,
            wave_id=wave_id,
            limit=1000
        )
        
        stats = AnalyticsService.get_load_statistics(
            db=db,
            project_id=project_id,
            wave_id=wave_id,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "export_timestamp": datetime.utcnow().isoformat(),
            "filters": {
                "project_id": str(project_id) if project_id else None,
                "wave_id": str(wave_id) if wave_id else None,
                "date_from": date_from.isoformat() if date_from else None,
                "date_to": date_to.isoformat() if date_to else None
            },
            "summary": stats,
            "load_jobs": history
        }
    
    # ========================================================================
    # Export Quality Metrics
    # ========================================================================
    
    @staticmethod
    def export_quality_report_csv(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None
    ) -> str:
        """
        Export quality metrics as CSV
        """
        query = db.query(Reconciliation)
        
        if project_id:
            query = query.filter(Reconciliation.project_id == project_id)
        if wave_id:
            query = query.filter(Reconciliation.wave_id == wave_id)
        
        reconciliations = query.order_by(Reconciliation.created_at.desc()).all()
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'Reconciliation ID',
            'Reconciliation Name',
            'Type',
            'Status',
            'Source Record Count',
            'Oracle Record Count',
            'Matched Count',
            'Discrepancy Count',
            'Match Percentage',
            'Approved',
            'Rejected',
            'Created At',
            'Load Job ID'
        ])
        
        writer.writeheader()
        
        for recon in reconciliations:
            writer.writerow({
                'Reconciliation ID': str(recon.id),
                'Reconciliation Name': recon.reconciliation_name or '',
                'Type': recon.reconciliation_type.value,
                'Status': recon.status.value,
                'Source Record Count': recon.source_record_count or 0,
                'Oracle Record Count': recon.oracle_record_count or 0,
                'Matched Count': recon.matched_record_count or 0,
                'Discrepancy Count': recon.discrepancy_count or 0,
                'Match Percentage': float(recon.match_percentage) if recon.match_percentage else 0,
                'Approved': 'Yes' if recon.approved else 'No',
                'Rejected': 'Yes' if recon.rejected else 'No',
                'Created At': recon.created_at.isoformat() if recon.created_at else '',
                'Load Job ID': str(recon.load_job_id) if recon.load_job_id else ''
            })
        
        return output.getvalue()
    
    # ========================================================================
    # Export Discrepancies
    # ========================================================================
    
    @staticmethod
    def export_discrepancies_csv(
        db: Session,
        reconciliation_id: UUID
    ) -> str:
        """
        Export discrepancies for a reconciliation as CSV
        """
        discrepancies = db.query(ReconciliationDiscrepancy).filter(
            ReconciliationDiscrepancy.reconciliation_id == reconciliation_id
        ).order_by(ReconciliationDiscrepancy.created_at).all()
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'Discrepancy ID',
            'Type',
            'Severity',
            'Status',
            'Source Row Number',
            'Source Record ID',
            'Oracle Object ID',
            'Field Name',
            'Source Value',
            'Oracle Value',
            'Resolution Notes',
            'Resolved By',
            'Resolved At'
        ])
        
        writer.writeheader()
        
        for disc in discrepancies:
            writer.writerow({
                'Discrepancy ID': str(disc.id),
                'Type': disc.discrepancy_type,
                'Severity': disc.severity or '',
                'Status': disc.status.value,
                'Source Row Number': disc.source_row_number or '',
                'Source Record ID': disc.source_record_id or '',
                'Oracle Object ID': disc.oracle_object_id or '',
                'Field Name': disc.field_name or '',
                'Source Value': disc.source_value or '',
                'Oracle Value': disc.oracle_value or '',
                'Resolution Notes': disc.resolution_notes or '',
                'Resolved By': disc.resolved_by or '',
                'Resolved At': disc.resolved_at.isoformat() if disc.resolved_at else ''
            })
        
        return output.getvalue()
    
    # ========================================================================
    # Export Sign-offs
    # ========================================================================
    
    @staticmethod
    def export_sign_offs_csv(
        db: Session,
        project_id: UUID,
        wave_id: Optional[UUID] = None
    ) -> str:
        """
        Export sign-offs as CSV
        """
        query = db.query(WorkflowSignOff).filter(WorkflowSignOff.project_id == project_id)
        
        if wave_id:
            query = query.filter(WorkflowSignOff.wave_id == wave_id)
        
        sign_offs = query.order_by(WorkflowSignOff.stage, WorkflowSignOff.created_at).all()
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'Sign-off ID',
            'Stage',
            'Role',
            'Status',
            'Signed By',
            'Signed By Email',
            'Signed At',
            'Comments',
            'Rejection Reason',
            'Prerequisites Met',
            'Can Proceed',
            'Created At'
        ])
        
        writer.writeheader()
        
        for sign_off in sign_offs:
            writer.writerow({
                'Sign-off ID': str(sign_off.id),
                'Stage': sign_off.stage.value,
                'Role': sign_off.role.value,
                'Status': sign_off.status.value,
                'Signed By': sign_off.signed_by or '',
                'Signed By Email': sign_off.signed_by_email or '',
                'Signed At': sign_off.signed_at.isoformat() if sign_off.signed_at else '',
                'Comments': sign_off.comments or '',
                'Rejection Reason': sign_off.rejection_reason or '',
                'Prerequisites Met': 'Yes' if sign_off.prerequisites_met else 'No',
                'Can Proceed': 'Yes' if sign_off.can_proceed else 'No',
                'Created At': sign_off.created_at.isoformat() if sign_off.created_at else ''
            })
        
        return output.getvalue()
    
    # ========================================================================
    # Generate Custom Reports
    # ========================================================================
    
    @staticmethod
    def generate_executive_report(
        db: Session,
        project_id: UUID,
        wave_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive executive report
        """
        # Get dashboard data
        dashboard = AnalyticsService.get_executive_dashboard(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Get stage progress
        from services.sign_off_service import SignOffService
        stage_progress = SignOffService.get_stage_progress(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Get recent activity
        recent_jobs = AnalyticsService.get_load_history(
            db=db,
            project_id=project_id,
            wave_id=wave_id,
            limit=10
        )
        
        return {
            "report_type": "EXECUTIVE_SUMMARY",
            "generated_at": datetime.utcnow().isoformat(),
            "project_id": str(project_id),
            "wave_id": str(wave_id) if wave_id else None,
            "executive_summary": dashboard["summary"],
            "detailed_metrics": {
                "load_statistics": dashboard["load_statistics"],
                "quality_metrics": dashboard["quality_metrics"],
                "performance_metrics": dashboard["performance_metrics"]
            },
            "approval_workflow": {
                "sign_off_progress": dashboard["sign_off_progress"],
                "stage_details": stage_progress
            },
            "recent_activity": recent_jobs
        }
    
    @staticmethod
    def generate_quality_report(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        Generate data quality report
        """
        quality_metrics = AnalyticsService.get_quality_metrics(
            db=db,
            project_id=project_id,
            wave_id=wave_id,
            date_from=date_from,
            date_to=date_to
        )
        
        # Get top discrepancies
        query = db.query(ReconciliationDiscrepancy)
        
        if project_id:
            query = query.join(Reconciliation).filter(
                Reconciliation.project_id == project_id
            )
        if wave_id:
            query = query.join(Reconciliation).filter(
                Reconciliation.wave_id == wave_id
            )
        
        top_discrepancies = query.order_by(
            ReconciliationDiscrepancy.severity.desc(),
            ReconciliationDiscrepancy.created_at.desc()
        ).limit(20).all()
        
        return {
            "report_type": "DATA_QUALITY",
            "generated_at": datetime.utcnow().isoformat(),
            "quality_metrics": quality_metrics,
            "top_discrepancies": [
                {
                    "id": str(disc.id),
                    "type": disc.discrepancy_type,
                    "severity": disc.severity,
                    "status": disc.status.value,
                    "field_name": disc.field_name,
                    "created_at": disc.created_at.isoformat() if disc.created_at else None
                }
                for disc in top_discrepancies
            ]
        }
    
    @staticmethod
    def generate_performance_report(
        db: Session,
        project_id: Optional[UUID] = None,
        wave_id: Optional[UUID] = None,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        Generate performance analytics report
        """
        performance = AnalyticsService.get_performance_analytics(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Get trends
        trends = AnalyticsService.get_trends(
            db=db,
            metric="success_rate",
            grouping="daily",
            project_id=project_id,
            wave_id=wave_id,
            days_back=days_back
        )
        
        return {
            "report_type": "PERFORMANCE_ANALYTICS",
            "generated_at": datetime.utcnow().isoformat(),
            "performance_metrics": performance,
            "trends": trends
        }
    
    @staticmethod
    def generate_sign_off_report(
        db: Session,
        project_id: UUID,
        wave_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """
        Generate sign-off progress report
        """
        from services.sign_off_service import SignOffService
        
        # Get stage progress
        stage_progress = SignOffService.get_stage_progress(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        # Get all sign-offs
        sign_offs, total = SignOffService.list_sign_offs(
            db=db,
            project_id=project_id,
            wave_id=wave_id,
            limit=1000
        )
        
        # Get pending sign-offs
        pending = SignOffService.get_pending_sign_offs(
            db=db,
            project_id=project_id,
            wave_id=wave_id
        )
        
        return {
            "report_type": "SIGN_OFF_PROGRESS",
            "generated_at": datetime.utcnow().isoformat(),
            "project_id": str(project_id),
            "wave_id": str(wave_id) if wave_id else None,
            "stage_progress": stage_progress,
            "total_sign_offs": total,
            "pending_sign_offs": len(pending),
            "pending_details": [
                {
                    "id": str(so.id),
                    "stage": so.stage.value,
                    "role": so.role.value,
                    "created_at": so.created_at.isoformat() if so.created_at else None
                }
                for so in pending
            ]
        }
