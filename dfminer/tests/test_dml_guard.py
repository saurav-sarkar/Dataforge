"""
Tests for DFMiner DML Guard — ensures only SELECT queries pass.
"""
import pytest
from src.services.dml_guard import validate_sql, DMLGuardError


class TestDMLGuardAllowed:
    """SQL statements that MUST be allowed."""

    def test_simple_select(self):
        validate_sql("SELECT 1 FROM DUAL")

    def test_select_star(self):
        validate_sql("SELECT * FROM PER_ALL_PEOPLE_F")

    def test_select_with_where(self):
        validate_sql("SELECT employee_id, first_name FROM PER_ALL_PEOPLE_F WHERE rownum <= 10")

    def test_select_with_join(self):
        validate_sql(
            "SELECT a.person_id, b.assignment_id "
            "FROM PER_ALL_PEOPLE_F a JOIN PER_ALL_ASSIGNMENTS_F b ON a.person_id = b.person_id"
        )

    def test_select_with_subquery(self):
        validate_sql(
            "SELECT * FROM HZ_PARTIES WHERE party_id IN (SELECT party_id FROM HZ_CUST_ACCOUNTS)"
        )

    def test_with_cte(self):
        validate_sql(
            "WITH cte AS (SELECT person_id FROM PER_ALL_PEOPLE_F) "
            "SELECT * FROM cte"
        )

    def test_select_with_aggregate(self):
        validate_sql("SELECT COUNT(*), department_id FROM PER_ALL_PEOPLE_F GROUP BY department_id")

    def test_select_with_case_variation(self):
        validate_sql("select employee_id from PER_ALL_PEOPLE_F")

    def test_keyword_inside_string_literal(self):
        validate_sql("SELECT * FROM employees WHERE name = 'INSERT Manager'")

    def test_keyword_in_single_line_comment(self):
        validate_sql("SELECT 1 FROM DUAL -- DROP TABLE evil")

    def test_keyword_in_multi_line_comment(self):
        validate_sql("SELECT 1 FROM DUAL /* DELETE FROM evil */")


class TestDMLGuardBlocked:
    """SQL statements that MUST be blocked."""

    def test_insert(self):
        with pytest.raises(DMLGuardError, match="INSERT"):
            validate_sql("INSERT INTO employees (name) VALUES ('test')")

    def test_update(self):
        with pytest.raises(DMLGuardError, match="UPDATE"):
            validate_sql("UPDATE employees SET name = 'test'")

    def test_delete(self):
        with pytest.raises(DMLGuardError, match="DELETE"):
            validate_sql("DELETE FROM employees WHERE id = 1")

    def test_drop(self):
        with pytest.raises(DMLGuardError, match="DROP"):
            validate_sql("DROP TABLE employees")

    def test_create(self):
        with pytest.raises(DMLGuardError, match="CREATE"):
            validate_sql("CREATE TABLE evil (id INT)")

    def test_alter(self):
        with pytest.raises(DMLGuardError, match="ALTER"):
            validate_sql("ALTER TABLE employees ADD COLUMN evil TEXT")

    def test_truncate(self):
        with pytest.raises(DMLGuardError, match="TRUNCATE"):
            validate_sql("TRUNCATE TABLE employees")

    def test_merge(self):
        with pytest.raises(DMLGuardError, match="MERGE"):
            validate_sql("MERGE INTO target USING source ON (1=1) WHEN MATCHED THEN UPDATE SET x=1")

    def test_grant(self):
        with pytest.raises(DMLGuardError, match="GRANT"):
            validate_sql("GRANT SELECT ON employees TO evil_user")

    def test_execute(self):
        with pytest.raises(DMLGuardError, match="EXECUTE"):
            validate_sql("EXECUTE evil_procedure()")

    def test_empty_sql(self):
        with pytest.raises(DMLGuardError, match="EMPTY"):
            validate_sql("")

    def test_whitespace_only(self):
        with pytest.raises(DMLGuardError, match="EMPTY"):
            validate_sql("   ")

    def test_non_select_statement(self):
        with pytest.raises(DMLGuardError, match="NON-SELECT"):
            validate_sql("SHOW TABLES")

    def test_insert_mixed_case(self):
        with pytest.raises(DMLGuardError, match="INSERT"):
            validate_sql("InSeRt INTO employees (name) VALUES ('test')")

    def test_select_then_insert(self):
        with pytest.raises(DMLGuardError, match="INSERT"):
            validate_sql("SELECT 1; INSERT INTO evil (x) VALUES (1)")

    def test_begin_block_suggests_with_function(self):
        with pytest.raises(DMLGuardError, match="WITH FUNCTION"):
            validate_sql("BEGIN DBMS_OUTPUT.PUT_LINE('hello'); END;")


class TestDMLGuardWithFunction:
    """WITH FUNCTION ... SELECT (Oracle 12c+ inline PL/SQL)."""

    def test_with_function_basic(self):
        validate_sql(
            "WITH FUNCTION fn RETURN NUMBER IS BEGIN RETURN 42; END; "
            "SELECT fn FROM DUAL"
        )

    def test_with_function_case_insensitive(self):
        validate_sql(
            "with function get_val return varchar2 is begin return 'ok'; end; "
            "select get_val from dual"
        )

    def test_with_function_no_select_blocked(self):
        with pytest.raises(DMLGuardError, match="WITH_FUNCTION_NO_SELECT"):
            validate_sql("WITH FUNCTION fn RETURN NUMBER IS BEGIN RETURN 42; END;")

    def test_with_function_containing_drop_blocked(self):
        with pytest.raises(DMLGuardError, match="DROP"):
            validate_sql(
                "WITH FUNCTION fn RETURN NUMBER IS BEGIN RETURN 42; END; "
                "DROP TABLE evil; SELECT fn FROM DUAL"
            )

    def test_with_function_containing_insert_blocked(self):
        with pytest.raises(DMLGuardError, match="INSERT"):
            validate_sql(
                "WITH FUNCTION fn RETURN NUMBER IS BEGIN RETURN 42; END; "
                "INSERT INTO evil (x) VALUES (1); SELECT fn FROM DUAL"
            )

    def test_with_function_complex(self):
        validate_sql(
            "WITH FUNCTION calc_bonus(salary NUMBER) RETURN NUMBER IS "
            "BEGIN RETURN salary * 0.1; END; "
            "SELECT employee_id, calc_bonus(salary) AS bonus "
            "FROM PER_ALL_PEOPLE_F WHERE ROWNUM <= 10"
        )
