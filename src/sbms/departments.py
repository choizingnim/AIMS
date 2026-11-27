"""Department views use existing namespaces; bundled demos have a read-only grouping."""

from typing import Literal

from sqlalchemy import case

from sbms.models import Skill

Department = Literal[
    "development", "operations", "marketing", "finance", "human-resources", "product", "sales"
]
DEPARTMENTS = (
    "development",
    "operations",
    "marketing",
    "finance",
    "human-resources",
    "product",
    "sales",
)
DEMO_DEPARTMENTS = {
    "code-review": "development",
    "test-writer": "development",
    "csv-cleaner": "operations",
    "chart-builder": "marketing",
    "pdf-tables": "finance",
    "meeting-notes": "human-resources",
    "paper-summary": "product",
    "text-translator": "sales",
}


def department_for_skill(skill):
    if skill.namespace in DEPARTMENTS:
        return skill.namespace
    if skill.namespace == "demo":
        return DEMO_DEPARTMENTS.get(skill.name, "development")
    # Keep older, unassigned libraries reachable without rewriting their namespaces.
    return "development"


def department_filter(department):
    return (
        case(
            (Skill.namespace.in_(DEPARTMENTS), Skill.namespace),
            (
                Skill.namespace == "demo",
                case(DEMO_DEPARTMENTS, value=Skill.name, else_="development"),
            ),
            else_="development",
        )
        == department
    )
