"""
Rule Simulator Endpoints
RESTful API endpoints for simulating rules, validation, conflict detection, and scenario generation.
"""

from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from api.dependencies import get_db, get_current_user_required
from schemas.rule_simulator_schemas import (
    SimulationRequest,
    SimulationResult,
    RulesetSimulationRequest,
    RulesetSimulationResult,
    RuleValidationRequest,
    RuleValidationResult,
    ConflictDetectionRequest,
    ConflictDetectionResult,
    SampleScenariosResponse
)
from services.rule_simulator_service import RuleSimulatorService

router = APIRouter()


@router.post(
    "/{rule_id}/simulate",
    response_model=SimulationResult,
    summary="Simulate single rule",
    description="Test a rule against sample data before production deployment"
)
async def simulate_single_rule(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    request: SimulationRequest = ...,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_user_required)
):
    """
    Simulate execution of a single rule against sample data.
    
    **Use Cases:**
    - Test a rule before deploying to production
    - Preview transformations on sample data
    - Debug rule logic
    - Validate rule behavior
    
    **Request Body:**
    - **sample_data**: Dictionary with sample record
    - **field_name**: Optional specific field to transform
    
    **Response:**
    - Original and transformed data
    - Step-by-step transformation
    - Execution time
    - Success/failure status
    
    **Example:**
    ```json
    {
      "sample_data": {"address": "123  Main   Street"},
      "field_name": "address"
    }
    ```
    """
    service = RuleSimulatorService(db)
    
    try:
        result = service.simulate_single_rule(rule_id, request)
        return result
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation error: {str(e)}"
        )


@router.post(
    "/simulate-ruleset",
    response_model=RulesetSimulationResult,
    summary="Simulate multiple rules",
    description="Test multiple rules in sequence to preview transformation pipeline"
)
async def simulate_ruleset(
    request: RulesetSimulationRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Simulate execution of multiple rules in sequence.
    
    **Use Cases:**
    - Test rule execution order
    - Validate rule chains
    - Preview multi-step transformations
    - Check for rule interactions
    
    **Request Body:**
    - **rule_ids**: List of rule IDs in execution order
    - **sample_data**: Sample record to transform
    - **stop_on_error**: Stop if a rule fails (default: false)
    
    **Response:**
    - Original and final data
    - Individual rule results
    - Success/failure counts
    - Execution timeline
    
    **Example:**
    ```json
    {
      "rule_ids": ["uuid1", "uuid2", "uuid3"],
      "sample_data": {"address": "123  Main Street", "city": "boston"},
      "stop_on_error": false
    }
    ```
    """
    service = RuleSimulatorService(db)
    
    try:
        result = service.simulate_ruleset(request)
        return result
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Simulation error: {str(e)}"
        )


@router.post(
    "/validate-definition",
    response_model=RuleValidationResult,
    summary="Validate rule definition",
    description="Validate a rule definition before creating or updating"
)
async def validate_rule_definition(
    request: RuleValidationRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Validate a rule definition before creating/updating.
    
    **Use Cases:**
    - Pre-validate rule syntax before saving
    - Check for common errors
    - Get validation suggestions
    - Ensure rule correctness
    
    **Supported Rule Types:**
    - REGEX: Pattern and replacement validation
    - VALIDATION: Required fields check
    - FUNCTION: Function name validation
    - SQL: Query syntax validation
    - PYTHON: Code structure validation
    - LOOKUP: Lookup table validation
    - API: Endpoint validation
    
    **Request Body:**
    ```json
    {
      "rule_type": "REGEX",
      "rule_definition": {
        "pattern": "\\\\s+",
        "replacement": " "
      }
    }
    ```
    
    **Response:**
    - is_valid: Boolean
    - issues: List of validation issues with severity (ERROR, WARNING, INFO)
    - suggestions: Recommendations for fixes
    """
    service = RuleSimulatorService(db)
    
    try:
        result = service.validate_rule_definition(request)
        return result
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validation error: {str(e)}"
        )


@router.post(
    "/detect-conflicts",
    response_model=ConflictDetectionResult,
    summary="Detect rule conflicts",
    description="Detect conflicts between multiple rules"
)
async def detect_conflicts(
    request: ConflictDetectionRequest = ...,
    db: Session = Depends(get_db)
):
    """
    Detect conflicts between multiple rules.
    
    **Use Cases:**
    - Find contradicting rules
    - Identify redundant rules
    - Check for order dependencies
    - Validate ruleset integrity
    
    **Conflict Types:**
    - **CONTRADICTORY**: Rules that undo each other (e.g., upper + lower)
    - **REDUNDANT**: Duplicate or overlapping rules
    - **ORDER_DEPENDENT**: Rules sensitive to execution order
    
    **Severity Levels:**
    - **HIGH**: Critical conflicts requiring immediate attention
    - **MEDIUM**: Potential issues worth reviewing
    - **LOW**: Minor optimizations
    
    **Request Body:**
    ```json
    {
      "rule_ids": ["uuid1", "uuid2"],
      "sample_data": {"field": "test"}
    }
    ```
    
    **Response:**
    - Total rules checked
    - Number of conflicts found
    - Detailed conflict descriptions
    - Recommendations for resolution
    """
    service = RuleSimulatorService(db)
    
    try:
        result = service.detect_conflicts(request)
        return result
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Conflict detection error: {str(e)}"
        )


@router.get(
    "/{rule_id}/scenarios",
    response_model=SampleScenariosResponse,
    summary="Generate sample scenarios",
    description="Auto-generate sample test scenarios for a rule"
)
async def generate_sample_scenarios(
    rule_id: str = Path(..., description="Rule ID (UUID)"),
    db: Session = Depends(get_db)
):
    """
    Generate sample test scenarios for a rule.
    
    **Use Cases:**
    - Get example inputs/outputs
    - Generate test cases automatically
    - Understand rule behavior
    - Create documentation examples
    
    **Response:**
    - Multiple test scenarios
    - Input data examples
    - Expected output
    - Explanations
    
    **Scenario Types:**
    - **Success scenarios**: Valid inputs that pass
    - **Failure scenarios**: Invalid inputs that fail
    - **Edge cases**: Boundary conditions
    - **No-match scenarios**: Inputs that don't change
    """
    service = RuleSimulatorService(db)
    
    try:
        result = service.generate_sample_scenarios(rule_id)
        return result
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Scenario generation error: {str(e)}"
        )


@router.get(
    "/health",
    summary="Simulator health check",
    description="Health check endpoint for rule simulator service"
)
async def simulator_health_check():
    """
    Health check endpoint for rule simulator service.
    """
    return {
        "status": "healthy",
        "service": "rule-simulator",
        "capabilities": [
            "single_rule_simulation",
            "ruleset_simulation",
            "rule_validation",
            "conflict_detection",
            "scenario_generation"
        ]
    }
