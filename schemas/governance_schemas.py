"""
Enhanced Governance API Schemas
issue tracking with comments, history, and fine-grained data tracking
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict, field_validator
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class IssueSeverity(str, Enum):
    """Issue severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueStatus(str, Enum):
    """Issue status values"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    PENDING_REVIEW = "pending_review"
    RESOLVED = "resolved"
    CLOSED = "closed"
    DEFERRED = "deferred"
    REOPENED = "reopened"


class IssueType(str, Enum):
    """Issue type categories"""
    DATA_QUALITY = "data_quality"
    VALIDATION = "validation"
    TRANSFORMATION = "transformation"
    BUSINESS_RULE = "business_rule"
    TECHNICAL = "technical"
    CONFIGURATION = "configuration"
    MAPPING = "mapping"
    RECONCILIATION = "reconciliation"
    OTHER = "other"


class IssueSource(str, Enum):
    """How the issue was created"""
    MANUAL = "manual"
    AUTO_VALIDATION = "auto_validation"
    AUTO_RULE = "auto_rule"
    AUTO_PROFILING = "auto_profiling"
    AUTO_RECONCILIATION = "auto_reconciliation"
    API = "api"
    IMPORT = "import"


class CommentType(str, Enum):
    """Comment type"""
    COMMENT = "comment"
    RESOLUTION = "resolution"
    STATUS_CHANGE = "status_change"
    ASSIGNMENT = "assignment"
    SYSTEM = "system"


# ============================================================================
# Fine-Grained Data Tracking Schemas
# ============================================================================

class AffectedRow(BaseModel):
    """Schema for affected row tracking"""
    row_id: Optional[str] = Field(None, description="Unique row identifier")
    row_number: Optional[int] = Field(None, description="Row number in dataset")
    primary_key_values: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Primary key values for the row"
    )


class AffectedCell(BaseModel):
    """Schema for affected cell tracking"""
    row_id: Optional[str] = None
    row_number: Optional[int] = None
    column: str = Field(..., description="Column name")
    current_value: Optional[str] = Field(None, description="Current cell value")
    expected_value: Optional[str] = Field(None, description="Expected value")
    error_message: Optional[str] = Field(None, description="Validation error")


class AffectedData(BaseModel):
    """Schema for fine-grained affected data tracking"""
    table_name: Optional[str] = Field(None, description="Dataset table name")
    rows: List[AffectedRow] = Field(
        default_factory=list,
        description="Affected rows"
    )
    columns: List[str] = Field(
        default_factory=list,
        description="Affected column names"
    )
    cells: List[AffectedCell] = Field(
        default_factory=list,
        description="Specific cells with issues"
    )
    sample_data: Optional[List[Dict[str, Any]]] = Field(
        default_factory=list,
        description="Sample of affected records"
    )
    query: Optional[str] = Field(
        None,
        description="SQL query to reproduce the affected data"
    )


# ============================================================================
# Issue Schemas - Enhanced
# ============================================================================

class IssueBase(BaseModel):
    """Base schema for Issue"""
    project_id: UUID
    wave_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    rule_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None

    parent_issue_id: Optional[UUID] = Field(None, description="Parent issue for sub-issues")
    
    title: str = Field(..., min_length=1, max_length=200)
    description: str
    
    issue_type: IssueType
    category: Optional[str] = Field(None, max_length=100, description="Custom category")
    severity: IssueSeverity
    priority: int = Field(3, ge=1, le=5, description="1=Highest, 5=Lowest")
    
    assigned_to: Optional[str] = Field(None, description="Assigned user")
    
    # Fine-grained tracking
    affected_records: int = Field(0, ge=0)
    affected_fields: List[str] = Field(default_factory=list)
    affected_data: Optional[AffectedData] = None
    
    # Context for auto-generated issues
    validation_context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Rule/validation execution context"
    )
    
    evidence: Dict[str, Any] = Field(default_factory=dict)
    attachments: List[Dict[str, str]] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    
    due_date: Optional[datetime] = None
    estimated_hours: Optional[int] = Field(None, ge=0)
    
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IssueCreate(IssueBase):
    """Schema for creating an issue"""
    raised_by: str
    source: IssueSource = Field(IssueSource.MANUAL, description="How issue was created")
    is_auto_generated: bool = Field(False, description="Auto-generated by system")
    status: IssueStatus = Field(IssueStatus.OPEN, description="Initial status")


class IssueUpdate(BaseModel):
    """Schema for updating an issue"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    issue_type: Optional[IssueType] = None
    category: Optional[str] = None
    severity: Optional[IssueSeverity] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[IssueStatus] = None
    assigned_to: Optional[str] = None

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None
    
    affected_records: Optional[int] = None
    affected_fields: Optional[List[str]] = None
    affected_data: Optional[AffectedData] = None
    
    resolution: Optional[str] = None
    resolved_by: Optional[str] = None
    
    validation_context: Optional[Dict[str, Any]] = None
    evidence: Optional[Dict[str, Any]] = None
    attachments: Optional[List[Dict[str, str]]] = None
    tags: Optional[List[str]] = None
    
    due_date: Optional[datetime] = None
    estimated_hours: Optional[int] = None
    actual_hours: Optional[int] = None
    
    watchers: Optional[List[str]] = Field(None, description="Add/update watchers")
    metadata: Optional[Dict[str, Any]] = None


class IssueResponse(IssueBase):
    """Schema for Issue response"""
    id: UUID
    issue_number: str
    status: IssueStatus
    source: IssueSource
    is_auto_generated: bool
    
    raised_by: str
    raised_at: datetime = Field(..., description="When issue was raised")
    
    resolution: Optional[str] = None
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    
    actual_hours: Optional[int] = None
    watchers: List[str] = Field(default_factory=list)

    created_at: datetime
    created_by: str
    updated_at: datetime
    updated_by: Optional[str] = None

    # Extended information
    project_name: Optional[str] = None
    wave_name: Optional[str] = None
    dataset_name: Optional[str] = None
    rule_name: Optional[str] = None
    batch_name: Optional[str] = None

    # Counts
    comment_count: int = Field(0, description="Number of comments")
    sub_issue_count: int = Field(0, description="Number of sub-issues")
    linked_decision_count: int = Field(0, description="Number of linked decisions")

    @field_validator('watchers', mode='before')
    @classmethod
    def watchers_default(cls, v):
        return v if v is not None else []

    @field_validator('metadata', mode='before')
    @classmethod
    def metadata_default(cls, v):
        return v if isinstance(v, dict) else {}

    model_config = ConfigDict(from_attributes=True)


class IssueListResponse(BaseModel):
    """Schema for paginated list of issues"""
    items: List[IssueResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Issue Comment Schemas
# ============================================================================

class CommentCreate(BaseModel):
    """Schema for creating a comment"""
    comment: str = Field(..., min_length=1)
    comment_type: CommentType = Field(CommentType.COMMENT)
    parent_comment_id: Optional[UUID] = Field(None, description="For threaded replies")
    mentions: List[str] = Field(default_factory=list, description="@mentioned users")
    attachments: List[Dict[str, str]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CommentUpdate(BaseModel):
    """Schema for updating a comment"""
    comment: str = Field(..., min_length=1)
    attachments: Optional[List[Dict[str, str]]] = None


class CommentResponse(BaseModel):
    """Schema for comment response"""
    id: UUID
    issue_id: UUID
    comment_type: CommentType
    comment: str
    commented_by: str
    mentions: List[str]
    attachments: List[Dict[str, str]]
    parent_comment_id: Optional[UUID] = None
    old_status: Optional[str] = None
    new_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    is_edited: bool
    
    # For threaded comments
    reply_count: int = Field(0, description="Number of replies")
    
    model_config = ConfigDict(from_attributes=True)


class CommentListResponse(BaseModel):
    """Schema for paginated list of comments"""
    items: List[CommentResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Issue History Schemas
# ============================================================================

class HistoryResponse(BaseModel):
    """Schema for history entry"""
    id: UUID
    issue_id: UUID
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    old_value_json: Optional[Dict[str, Any]] = None
    new_value_json: Optional[Dict[str, Any]] = None
    change_type: str
    change_description: Optional[str] = None
    changed_by: str
    changed_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class HistoryListResponse(BaseModel):
    """Schema for paginated list of history entries"""
    items: List[HistoryResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ============================================================================
# Issue Statistics Schemas
# ============================================================================

class IssueStatistics(BaseModel):
    """Schema for issue statistics"""
    total_issues: int
    by_status: Dict[str, int] = Field(default_factory=dict)
    by_severity: Dict[str, int] = Field(default_factory=dict)
    by_type: Dict[str, int] = Field(default_factory=dict)
    by_source: Dict[str, int] = Field(default_factory=dict)
    
    open_issues: int
    auto_generated_issues: int
    manual_issues: int
    resolved_issues: int
    average_resolution_time_hours: Optional[float] = None
    
    critical_open: int = Field(0, description="Open critical issues")
    high_open: int = Field(0, description="Open high severity issues")


# ============================================================================
# Auto-Generation Schemas
# ============================================================================

class AutoIssueGeneration(BaseModel):
    """Schema for auto-generating issues from validation/rule failures"""
    source: IssueSource
    rule_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    batch_id: Optional[UUID] = None
    
    issue_type: IssueType
    severity: IssueSeverity
    priority: int = Field(3, ge=1, le=5)
    
    title_template: str = Field(..., description="Template for issue title")
    description_template: str = Field(..., description="Template for description")
    
    affected_data: AffectedData
    validation_context: Dict[str, Any]
    evidence: Dict[str, Any] = Field(default_factory=dict)
    
    group_similar: bool = Field(
        True,
        description="Group similar issues instead of creating duplicates"
    )


class BulkIssueCreation(BaseModel):
    """Schema for creating multiple issues at once"""
    issues: List[IssueCreate]
    group_similar: bool = Field(True)
    assign_to: Optional[str] = None


# ============================================================================
# Decision Schemas (already created, enhanced versions)
# ============================================================================

class DecisionStatus(str, Enum):
    """Decision status values"""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"
    SUPERSEDED = "superseded"


class DecisionType(str, Enum):
    """Decision type categories - must match src/models/governance_models.DecisionType"""
    DATA_MAPPING = "data_mapping"
    BUSINESS_RULE = "business_rule"
    VALIDATION_RULE = "validation_rule"
    TRANSFORMATION_LOGIC = "transformation_logic"
    DATA_QUALITY = "data_quality"
    ENRICHMENT = "enrichment"
    DEDUPLICATION = "deduplication"
    EXCEPTION_HANDLING = "exception_handling"
    TECHNICAL = "technical"
    PROJECT_DELETION = "project_deletion"
    OTHER = "other"


class DecisionImpact(str, Enum):
    """Decision impact levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DecisionBase(BaseModel):
    """Base schema for Decision"""
    project_id: UUID
    wave_id: Optional[UUID] = None
    dataset_id: Optional[UUID] = None
    issue_id: Optional[UUID] = Field(None, description="Related issue")

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None

    title: str = Field(..., min_length=1, max_length=200)
    description: str
    
    decision_type: DecisionType
    impact: DecisionImpact
    
    rationale: Optional[str] = None
    alternatives_considered: List[str] = Field(default_factory=list)
    
    requires_client_approval: bool = False
    requires_technical_approval: bool = False
    requires_business_approval: bool = True
    
    evidence: Dict[str, Any] = Field(default_factory=dict)
    attachments: List[Dict[str, str]] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    due_date: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DecisionCreate(DecisionBase):
    """Schema for creating a decision"""
    proposed_by: str
    status: DecisionStatus = Field(DecisionStatus.DRAFT)


class DecisionUpdate(BaseModel):
    """Schema for updating a decision"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    decision_type: Optional[DecisionType] = None
    impact: Optional[DecisionImpact] = None
    status: Optional[DecisionStatus] = None
    rationale: Optional[str] = None
    alternatives_considered: Optional[List[str]] = None
    requires_client_approval: Optional[bool] = None
    requires_technical_approval: Optional[bool] = None
    requires_business_approval: Optional[bool] = None

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None

    evidence: Optional[Dict[str, Any]] = None
    attachments: Optional[List[Dict[str, str]]] = None
    tags: Optional[List[str]] = None
    due_date: Optional[datetime] = None
    metadata: Optional[Dict[str, Any]] = None


class DecisionApproval(BaseModel):
    """Schema for approving a decision"""
    approved: bool
    approved_by: str
    approval_notes: Optional[str] = None
    approval_type: str = Field(
        "business",
        description="Type: business, technical, client"
    )


class DecisionResponse(DecisionBase):
    """Schema for Decision response"""
    id: UUID
    decision_number: str
    status: DecisionStatus
    
    proposed_by: str
    proposed_at: datetime
    
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    approval_notes: Optional[str] = None
    
    client_approved_by: Optional[str] = None
    client_approved_at: Optional[datetime] = None
    client_approval_notes: Optional[str] = None
    
    implemented_by: Optional[str] = None
    implemented_at: Optional[datetime] = None
    implementation_notes: Optional[str] = None
    
    superseded_by_id: Optional[UUID] = None
    supersedes_id: Optional[UUID] = None
    
    created_at: datetime
    created_by: str
    updated_at: datetime
    updated_by: Optional[str] = None
    
    # Extended information
    project_name: Optional[str] = None
    wave_name: Optional[str] = None
    dataset_name: Optional[str] = None
    issue_number: Optional[str] = None
    issue_title: Optional[str] = None
    
    comment_count: int = Field(0)

    @field_validator('metadata', mode='before')
    @classmethod
    def metadata_default(cls, v):
        return v if isinstance(v, dict) else {}

    model_config = ConfigDict(from_attributes=True)


class DecisionListResponse(BaseModel):
    """Schema for paginated list of decisions"""
    items: List[DecisionResponse]
    total: int
    page: int
    page_size: int
    pages: int


class DecisionStatistics(BaseModel):
    """Schema for decision statistics"""
    total_decisions: int
    by_status: Dict[str, int] = Field(default_factory=dict)
    by_type: Dict[str, int] = Field(default_factory=dict)
    by_impact: Dict[str, int] = Field(default_factory=dict)
    pending_approval: int
    approved_decisions: int
    implemented_decisions: int
    requiring_client_approval: int
    average_approval_time_hours: Optional[float] = None


# ============================================================================
# Issue-Decision Linking
# ============================================================================

class IssueDecisionLink(BaseModel):
    """Schema for linking issues and decisions"""
    issue_id: UUID
    decision_id: UUID
    link_type: str = Field("resolves", description="resolves, relates, blocks")
    notes: Optional[str] = None


# ============================================================================
# Bulk Operations
# ============================================================================

class BulkStatusUpdate(BaseModel):
    """Schema for bulk status updates"""
    issue_ids: List[UUID]
    new_status: IssueStatus
    comment: Optional[str] = None
    updated_by: str


class BulkAssignment(BaseModel):
    """Schema for bulk assignment"""
    issue_ids: List[UUID]
    assigned_to: str
    comment: Optional[str] = None
    updated_by: str


# ============================================================================
# Task Enums
# ============================================================================

class TaskStatus(str, Enum):
    """Task lifecycle status"""
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    ON_HOLD = "on_hold"
    BLOCKED = "blocked"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskType(str, Enum):
    """Task type classification"""
    DATA_MAPPING = "data_mapping"
    DATA_VALIDATION = "data_validation"
    DATA_CLEANSING = "data_cleansing"
    CONFIGURATION = "configuration"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    REVIEW = "review"
    APPROVAL = "approval"
    DEPLOYMENT = "deployment"
    OTHER = "other"


class GovernanceItemType(str, Enum):
    """Polymorphic item type for cross-linking"""
    ISSUE = "issue"
    DECISION = "decision"
    TASK = "task"


class DependencyType(str, Enum):
    """Task dependency relationship type"""
    FINISH_TO_START = "finish_to_start"
    START_TO_START = "start_to_start"
    FINISH_TO_FINISH = "finish_to_finish"


class LinkType(str, Enum):
    """Cross-link relationship type between governance items"""
    RELATED = "related"
    BLOCKS = "blocks"
    CAUSED_BY = "caused_by"
    IMPLEMENTS = "implements"
    DERIVED_FROM = "derived_from"
    DUPLICATE = "duplicate"
    TRANSFERRED = "transferred"


class LabelCategory(str, Enum):
    """Governance label category"""
    PRIORITY = "priority"
    STATUS = "status"
    AREA = "area"
    WORKFLOW = "workflow"
    CUSTOM = "custom"


# ============================================================================
# Task Schemas
# ============================================================================

class TaskBase(BaseModel):
    """Base schema for Task"""
    project_id: UUID
    wave_id: Optional[UUID] = None

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None

    parent_task_id: Optional[UUID] = None

    title: str = Field(..., min_length=1, max_length=200)
    description: str

    task_type: TaskType
    priority: int = Field(3, ge=1, le=5)

    assigned_to: Optional[str] = None
    due_date: Optional[datetime] = None
    estimated_hours: Optional[int] = Field(None, ge=0)

    tags: List[str] = Field(default_factory=list)
    attachments: List[Dict[str, str]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class TaskCreate(TaskBase):
    """Schema for creating a task"""
    created_by: str
    status: TaskStatus = Field(TaskStatus.TODO)
    source_type: Optional[GovernanceItemType] = None
    source_id: Optional[UUID] = None


class TaskUpdate(BaseModel):
    """Schema for updating a task"""
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    task_type: Optional[TaskType] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[TaskStatus] = None
    assigned_to: Optional[str] = None

    # Metadata dimensions (Entity Hierarchy)
    operating_company_id: Optional[UUID] = None
    erp_system_id: Optional[UUID] = None
    erp_module_id: Optional[UUID] = None
    entity_type_id: Optional[UUID] = None
    sub_entity_type_id: Optional[UUID] = None
    due_date: Optional[datetime] = None
    estimated_hours: Optional[int] = Field(None, ge=0)
    actual_hours: Optional[int] = Field(None, ge=0)
    completion_pct: Optional[int] = Field(None, ge=0, le=100)
    tags: Optional[List[str]] = None
    attachments: Optional[List[Dict[str, str]]] = None
    watchers: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class TaskResponse(TaskBase):
    """Schema for Task response"""
    id: UUID
    task_number: str
    status: TaskStatus

    source_type: Optional[GovernanceItemType] = None
    source_id: Optional[UUID] = None

    assigned_at: Optional[datetime] = None
    actual_hours: Optional[int] = None
    completion_pct: int = Field(0)
    watchers: List[str] = Field(default_factory=list)

    created_at: datetime
    created_by: str
    updated_at: datetime
    updated_by: Optional[str] = None

    # Extended information
    project_name: Optional[str] = None
    wave_name: Optional[str] = None

    comment_count: int = Field(0)
    sub_task_count: int = Field(0)

    @field_validator('watchers', mode='before')
    @classmethod
    def watchers_default(cls, v):
        return v if v is not None else []

    @field_validator('metadata', mode='before')
    @classmethod
    def metadata_default(cls, v):
        return v if isinstance(v, dict) else {}

    model_config = ConfigDict(from_attributes=True)


class TaskListResponse(BaseModel):
    """Schema for paginated list of tasks"""
    items: List[TaskResponse]
    total: int
    page: int
    page_size: int
    pages: int


class TaskStatistics(BaseModel):
    """Schema for task statistics"""
    total_tasks: int
    by_status: Dict[str, int] = Field(default_factory=dict)
    by_type: Dict[str, int] = Field(default_factory=dict)
    by_priority: Dict[str, int] = Field(default_factory=dict)
    open_tasks: int
    blocked_tasks: int
    overdue_tasks: int
    average_completion_days: Optional[float] = None


class TaskDependencyCreate(BaseModel):
    """Schema for creating a task dependency"""
    depends_on_task_id: UUID
    dependency_type: DependencyType = Field(DependencyType.FINISH_TO_START)
    notes: Optional[str] = None


class TaskDependencyResponse(BaseModel):
    """Schema for task dependency response"""
    id: UUID
    task_id: UUID
    depends_on_task_id: UUID
    dependency_type: DependencyType
    task_number: Optional[str] = None
    depends_on_task_number: Optional[str] = None
    notes: Optional[str] = None
    created_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskBulkStatusUpdate(BaseModel):
    """Schema for bulk task status updates"""
    task_ids: List[UUID]
    new_status: TaskStatus
    comment: Optional[str] = None
    updated_by: str


class TaskBulkAssignment(BaseModel):
    """Schema for bulk task assignment"""
    task_ids: List[UUID]
    assigned_to: str
    comment: Optional[str] = None
    updated_by: str


# ============================================================================
# Governance Cross-Linking Schemas
# ============================================================================

class GovernanceLinkCreate(BaseModel):
    """Schema for creating a cross-link between governance items"""
    source_type: GovernanceItemType
    source_id: UUID
    target_type: GovernanceItemType
    target_id: UUID
    link_type: LinkType = Field(LinkType.RELATED)
    notes: Optional[str] = None


class GovernanceLinkResponse(BaseModel):
    """Schema for governance link response"""
    id: UUID
    source_type: GovernanceItemType
    source_id: UUID
    target_type: GovernanceItemType
    target_id: UUID
    link_type: LinkType
    notes: Optional[str] = None

    # Extended info (populated by service)
    source_title: Optional[str] = None
    source_number: Optional[str] = None
    target_title: Optional[str] = None
    target_number: Optional[str] = None

    created_by: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GovernanceLinkListResponse(BaseModel):
    """Schema for paginated list of governance links"""
    items: List[GovernanceLinkResponse]
    total: int


# ============================================================================
# Governance Label Schemas
# ============================================================================

class GovernanceLabelCreate(BaseModel):
    """Schema for creating a governance label"""
    project_id: UUID
    name: str = Field(..., min_length=1, max_length=100)
    color_hex: str = Field("#6B7280", max_length=7)
    category: LabelCategory = Field(LabelCategory.CUSTOM)
    icon: Optional[str] = None
    description: Optional[str] = None
    sort_order: int = Field(0)


class GovernanceLabelUpdate(BaseModel):
    """Schema for updating a governance label"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    color_hex: Optional[str] = Field(None, max_length=7)
    category: Optional[LabelCategory] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class GovernanceLabelResponse(BaseModel):
    """Schema for governance label response"""
    id: UUID
    project_id: UUID
    name: str
    color_hex: str
    category: LabelCategory
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: bool
    sort_order: int
    created_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GovernanceLabelListResponse(BaseModel):
    """Schema for list of governance labels"""
    items: List[GovernanceLabelResponse]
    total: int


class ItemLabelAssign(BaseModel):
    """Schema for assigning a label to a governance item"""
    item_type: GovernanceItemType
    item_id: UUID
    label_id: UUID


# ============================================================================
# SLA Configuration Schemas
# ============================================================================

class SLAConfigCreate(BaseModel):
    """Schema for creating an SLA configuration"""
    project_id: UUID
    item_type: GovernanceItemType
    severity: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    response_time_hours: int = Field(24, ge=1)
    resolution_time_hours: int = Field(72, ge=1)


class SLAConfigUpdate(BaseModel):
    """Schema for updating an SLA configuration"""
    severity: Optional[str] = None
    priority: Optional[int] = Field(None, ge=1, le=5)
    response_time_hours: Optional[int] = Field(None, ge=1)
    resolution_time_hours: Optional[int] = Field(None, ge=1)
    is_active: Optional[bool] = None


class SLAConfigResponse(BaseModel):
    """Schema for SLA configuration response"""
    id: UUID
    project_id: UUID
    item_type: GovernanceItemType
    severity: Optional[str] = None
    priority: Optional[int] = None
    response_time_hours: int
    resolution_time_hours: int
    is_active: bool
    created_by: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SLAConfigListResponse(BaseModel):
    """Schema for list of SLA configurations"""
    items: List[SLAConfigResponse]
    total: int


class AgingItem(BaseModel):
    """An item with its aging information"""
    item_type: GovernanceItemType
    item_id: UUID
    item_number: str
    title: str
    status: str
    priority: int
    created_at: datetime
    due_date: Optional[datetime] = None
    age_hours: float
    sla_response_hours: Optional[int] = None
    sla_resolution_hours: Optional[int] = None
    response_breached: bool = False
    resolution_breached: bool = False


class AgingReport(BaseModel):
    """Aging report for governance items"""
    items: List[AgingItem]
    total: int
    total_breached: int


# ============================================================================
# SAVED FILTER SCHEMAS
# ============================================================================

class SavedFilterCreate(BaseModel):
    """Schema for creating a saved filter"""
    project_id: UUID
    user_id: str
    filter_name: str
    item_type: GovernanceItemType
    filter_config: Dict[str, Any]
    is_default: bool = False


class SavedFilterUpdate(BaseModel):
    """Schema for updating a saved filter"""
    filter_name: Optional[str] = None
    filter_config: Optional[Dict[str, Any]] = None
    is_default: Optional[bool] = None


class SavedFilterResponse(BaseModel):
    """Schema for saved filter response"""
    id: UUID
    project_id: UUID
    user_id: str
    filter_name: str
    item_type: GovernanceItemType
    filter_config: Dict[str, Any]
    is_default: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SavedFilterListResponse(BaseModel):
    """Schema for list of saved filters"""
    items: List[SavedFilterResponse]
    total: int
