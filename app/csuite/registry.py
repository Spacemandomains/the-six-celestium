"""Agent registry for The Six (Seven) — AI C-Suite package.

cpo is the original agent shipped in the beta product and is included
here as the existing/reference role so the package is uniform; the other
six roles (cfo, cto, cmo, coo, chro, ceo) are new in this package.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class AgentInfo:
    role_id: str
    title: str
    description: str
    doc_types: tuple
    existing: bool = False

    @property
    def system_prompt_path(self):
        return f"prompts/{self.role_id}/system.md"

    @property
    def policies_path(self):
        return f"prompts/{self.role_id}/policies.md"

    def schema_path(self, doc_type):
        return f"schemas/{self.role_id}/{doc_type}.json"


AGENT_REGISTRY = {
    "cpo": AgentInfo(
        role_id="cpo", title="Chief Product Officer (CPO)",
        description="Product strategy and execution: what to build, in what order, and why.",
        doc_types=('feature_spec', 'prd', 'recap', 'release_notes', 'roadmap', 'sprint_plan', 'strategy_memo', 'technical_handoff', 'user_stories'), existing=True),
    "cfo": AgentInfo(
        role_id="cfo", title="Chief Financial Officer (CFO)",
        description="Money: budgets, forecasts, cash, pricing economics, and fundraising readiness.",
        doc_types=('budget_plan', 'cashflow_report', 'financial_forecast', 'fundraising_memo', 'pricing_analysis'), existing=False),
    "cto": AgentInfo(
        role_id="cto", title="Chief Technology Officer (CTO)",
        description="Technology: architecture, technical roadmap, engineering execution, and security.",
        doc_types=('architecture_doc', 'engineering_sprint_plan', 'security_review', 'tech_roadmap', 'technical_spec'), existing=False),
    "cmo": AgentInfo(
        role_id="cmo", title="Chief Marketing Officer (CMO)",
        description="Growth and brand: positioning, campaigns, content, and launches.",
        doc_types=('brand_messaging', 'campaign_plan', 'content_calendar', 'launch_plan', 'marketing_strategy'), existing=False),
    "coo": AgentInfo(
        role_id="coo", title="Chief Operating Officer (COO)",
        description="Execution: operations, processes, goals tracking, vendors, and delivery.",
        doc_types=('execution_report', 'okr_plan', 'operations_plan', 'process_doc', 'vendor_plan'), existing=False),
    "chro": AgentInfo(
        role_id="chro", title="Chief Human Resources Officer (CHRO)",
        description="People: hiring, onboarding, performance, and culture.",
        doc_types=('culture_handbook', 'hiring_plan', 'job_description', 'onboarding_plan', 'performance_review'), existing=False),
    "ceo": AgentInfo(
        role_id="ceo", title="Chief Executive Officer (CEO)",
        description="The whole company: strategy, decisions, priorities, and investor narrative.",
        doc_types=('ceo_strategy_memo', 'company_roadmap', 'executive_decision_brief', 'investor_update', 'priorities_plan'), existing=False),
}

ALL_ROLES = tuple(AGENT_REGISTRY.keys())
