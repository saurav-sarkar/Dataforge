"""
DFSecure — Report Export Service
Generate PDF and XLSX reports for compliance scans.
Uses reportlab for PDF generation (optional dependency).
"""
import io
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from src.models.security_scan import DFSecureSecurityScan
from src.models.security_scan_result import DFSecureSecurityScanResult
from src.models.fusion_user import DFSecureFusionUser
from src.models.sod_rule import DFSecureSoDViolation, DFSecureSoDRule
from src.models.compliance_tag import DFSecureComplianceTag

logger = logging.getLogger(__name__)


class ReportExportService:
    def __init__(self, db: Session):
        self.db = db

    def _get_tags_for_resource(self, resource_type: str, resource_id: str) -> list[DFSecureComplianceTag]:
        return (
            self.db.query(DFSecureComplianceTag)
            .filter_by(resource_type=resource_type, resource_id=resource_id, is_active=True)
            .all()
        )

    def _get_all_active_tags(self) -> list[DFSecureComplianceTag]:
        return self.db.query(DFSecureComplianceTag).filter_by(is_active=True).all()

    def _tags_summary(self, tags: list[DFSecureComplianceTag]) -> str:
        if not tags:
            return ""
        return ", ".join(f"{t.framework}:{t.control_id}" for t in tags)

    def export_scan_pdf(self, scan_id: str) -> bytes:
        """Generate a PDF compliance report for a scan."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.units import mm
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        except ImportError:
            raise ValueError("reportlab is required for PDF export. Install with: pip install reportlab")

        scan = self.db.query(DFSecureSecurityScan).filter_by(id=scan_id).first()
        if not scan:
            raise ValueError("Scan not found")

        # Fetch results
        results = (
            self.db.query(DFSecureSecurityScanResult)
            .filter_by(scan_id=scan_id)
            .order_by(DFSecureSecurityScanResult.entity_code, DFSecureSecurityScanResult.fusion_user_id)
            .all()
        )

        # Fetch SoD violations for this scan
        violations = (
            self.db.query(DFSecureSoDViolation)
            .filter_by(scan_id=scan_id)
            .all()
        )

        # Build user lookup
        user_ids = list({r.fusion_user_id for r in results})
        users = {u.id: u for u in self.db.query(DFSecureFusionUser).filter(DFSecureFusionUser.id.in_(user_ids)).all()} if user_ids else {}

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=20*mm, bottomMargin=15*mm, leftMargin=15*mm, rightMargin=15*mm)

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=16, spaceAfter=10)
        subtitle_style = ParagraphStyle('Subtitle', parent=styles['Normal'], fontSize=10, textColor=colors.grey, spaceAfter=8)
        heading_style = ParagraphStyle('Heading', parent=styles['Heading2'], fontSize=12, spaceAfter=6)

        elements = []

        # Title
        elements.append(Paragraph("DFSecure Compliance Report", title_style))
        elements.append(Paragraph(
            f"Scan ID: {scan.id[:8]}... | Type: {scan.scan_type} | Status: {scan.status}",
            subtitle_style
        ))
        elements.append(Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            subtitle_style
        ))
        elements.append(Spacer(1, 10))

        # Summary table
        elements.append(Paragraph("Summary", heading_style))
        total = (scan.users_compliant or 0) + (scan.users_non_compliant or 0)
        rate = round((scan.users_compliant or 0) / total * 100, 1) if total > 0 else 0

        summary_data = [
            ["Metric", "Value"],
            ["Total Users Scanned", str(scan.total_users or 0)],
            ["Compliant Users", str(scan.users_compliant or 0)],
            ["Non-Compliant Users", str(scan.users_non_compliant or 0)],
            ["Compliance Rate", f"{rate}%"],
            ["SoD Violations", str(len(violations))],
            ["Scan Started", str(scan.started_at or "—")],
            ["Scan Completed", str(scan.completed_at or "—")],
        ]
        summary_table = Table(summary_data, colWidths=[150, 300])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F2F2F2')]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))
        elements.append(summary_table)
        elements.append(Spacer(1, 15))

        # Non-compliant details
        non_compliant = [r for r in results if r.compliance_status != "COMPLIANT"]
        if non_compliant:
            elements.append(Paragraph(f"Non-Compliant Items ({len(non_compliant)})", heading_style))

            detail_data = [["User", "Entity", "Role", "Status", "Recommendation"]]
            for r in non_compliant[:100]:  # Limit to 100 rows
                user = users.get(r.fusion_user_id)
                detail_data.append([
                    user.username if user else r.fusion_user_id[:8],
                    r.entity_code,
                    r.required_role_code,
                    r.compliance_status,
                    (r.recommendation or "—")[:50],
                ])

            detail_table = Table(detail_data, colWidths=[80, 80, 100, 80, 140])
            detail_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#D04437')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#FFF5F5')]),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(detail_table)

            if len(non_compliant) > 100:
                elements.append(Spacer(1, 5))
                elements.append(Paragraph(f"... and {len(non_compliant) - 100} more items", subtitle_style))

        # SoD violations with compliance tags
        if violations:
            elements.append(Spacer(1, 15))
            elements.append(Paragraph(f"SoD Violations ({len(violations)})", heading_style))

            # Build tag lookup for SoD rules referenced by violations
            rule_ids = list({v.sod_rule_id for v in violations if v.sod_rule_id})
            rule_tags: dict[str, str] = {}
            if rule_ids:
                for rid in rule_ids:
                    tags = self._get_tags_for_resource("sod_rule", rid)
                    if tags:
                        rule_tags[rid] = self._tags_summary(tags)

            sod_data = [["User", "Role A", "Role B", "Severity", "Status", "Compliance Tags"]]
            for v in violations[:50]:
                user = users.get(v.fusion_user_id)
                sod_data.append([
                    user.username if user else v.fusion_user_id[:8],
                    v.role_code_a,
                    v.role_code_b,
                    v.severity,
                    v.status,
                    rule_tags.get(v.sod_rule_id, "") if v.sod_rule_id else "",
                ])

            sod_table = Table(sod_data, colWidths=[70, 100, 100, 55, 55, 100])
            sod_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#FF8C00')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#FFF8F0')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(sod_table)

        # Compliance tags summary
        all_tags = self._get_all_active_tags()
        assigned_tags = [t for t in all_tags if t.resource_type and t.resource_id]
        if assigned_tags:
            elements.append(Spacer(1, 15))
            elements.append(Paragraph(f"Compliance Tag Assignments ({len(assigned_tags)})", heading_style))

            tag_data = [["Framework", "Control ID", "Control Name", "Resource Type", "Resource ID"]]
            for t in assigned_tags[:100]:
                tag_data.append([
                    t.framework,
                    t.control_id,
                    (t.control_name or "")[:40],
                    t.resource_type,
                    str(t.resource_id)[:8] + "..." if t.resource_id else "",
                ])

            tag_table = Table(tag_data, colWidths=[65, 65, 150, 80, 80])
            tag_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7B61FF')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.lightgrey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8F5FF')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 3),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ]))
            elements.append(tag_table)

        # Footer
        elements.append(Spacer(1, 20))
        elements.append(Paragraph("Generated by DataForgeAI DFSecure", subtitle_style))

        doc.build(elements)
        return buf.getvalue()

    def export_scan_xlsx(self, scan_id: str) -> bytes:
        """Generate an XLSX compliance report for a scan."""
        try:
            import openpyxl
        except ImportError:
            raise ValueError("openpyxl is required")

        scan = self.db.query(DFSecureSecurityScan).filter_by(id=scan_id).first()
        if not scan:
            raise ValueError("Scan not found")

        results = (
            self.db.query(DFSecureSecurityScanResult)
            .filter_by(scan_id=scan_id)
            .order_by(DFSecureSecurityScanResult.entity_code, DFSecureSecurityScanResult.fusion_user_id)
            .all()
        )

        user_ids = list({r.fusion_user_id for r in results})
        users = {u.id: u for u in self.db.query(DFSecureFusionUser).filter(DFSecureFusionUser.id.in_(user_ids)).all()} if user_ids else {}

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Compliance Results"

        headers = ["Username", "Entity Code", "Operation", "Required Role", "Has Role", "Has Data Access", "Status", "Recommendation"]
        for col, h in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=h)
            cell.font = openpyxl.styles.Font(bold=True, color="FFFFFF")
            cell.fill = openpyxl.styles.PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")

        for row_num, r in enumerate(results, 2):
            user = users.get(r.fusion_user_id)
            ws.cell(row=row_num, column=1, value=user.username if user else r.fusion_user_id)
            ws.cell(row=row_num, column=2, value=r.entity_code)
            ws.cell(row=row_num, column=3, value=r.operation_type)
            ws.cell(row=row_num, column=4, value=r.required_role_code)
            ws.cell(row=row_num, column=5, value="Yes" if r.has_role else "No")
            ws.cell(row=row_num, column=6, value="Yes" if r.has_data_access else "No")
            ws.cell(row=row_num, column=7, value=r.compliance_status)
            ws.cell(row=row_num, column=8, value=r.recommendation or "")

        for i, w in enumerate([20, 20, 15, 35, 10, 15, 20, 50], 1):
            ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        # Compliance Tags sheet
        all_tags = self._get_all_active_tags()
        assigned_tags = [t for t in all_tags if t.resource_type and t.resource_id]
        if assigned_tags:
            ws_tags = wb.create_sheet("Compliance Tags")
            tag_headers = ["Framework", "Control ID", "Control Name", "Description", "Resource Type", "Resource ID"]
            header_font = openpyxl.styles.Font(bold=True, color="FFFFFF")
            header_fill = openpyxl.styles.PatternFill(start_color="7B61FF", end_color="7B61FF", fill_type="solid")
            for col, h in enumerate(tag_headers, 1):
                cell = ws_tags.cell(row=1, column=col, value=h)
                cell.font = header_font
                cell.fill = header_fill

            for row_num, t in enumerate(assigned_tags, 2):
                ws_tags.cell(row=row_num, column=1, value=t.framework)
                ws_tags.cell(row=row_num, column=2, value=t.control_id)
                ws_tags.cell(row=row_num, column=3, value=t.control_name)
                ws_tags.cell(row=row_num, column=4, value=t.description or "")
                ws_tags.cell(row=row_num, column=5, value=t.resource_type)
                ws_tags.cell(row=row_num, column=6, value=str(t.resource_id) if t.resource_id else "")

            for i, w in enumerate([12, 12, 35, 50, 15, 40], 1):
                ws_tags.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w

        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()
