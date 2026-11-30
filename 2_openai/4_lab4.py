"""
Lab 4: Deep Research, as a single script (from 4_lab4.ipynb).

Pipeline, orchestrated in plain Python with one Runner.run() per step:
  1. Planner Agent  -> decides which web searches to run (structured output)
  2. Search Agent   -> runs each search in parallel and summarizes it (hosted WebSearchTool)
  3. Writer Agent   -> turns the summaries into a long markdown report (structured output)
  4. Email Agent    -> converts the report to HTML and sends it via a function tool

Run from the 2_openai folder:  uv run 4_lab4.py
Note: WebSearchTool costs about 1 cent per call, so one run is roughly HOW_MANY_SEARCHES cents.
"""

import asyncio

from agents import Agent, Runner, WebSearchTool, function_tool, trace
from agents.model_settings import ModelSettings
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from messenger import push, send_email

load_dotenv(override=True)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MODEL_NAME = "gpt-5.4-mini"
USE_EMAIL = False  # False sends a Pushover notification instead of an email
HOW_MANY_SEARCHES = 5
QUERY = "Most popular AI Agent frameworks in 2026"


# ---------------------------------------------------------------------------
# Structured output types
# ---------------------------------------------------------------------------

class WebSearchItem(BaseModel):
    reason: str = Field(description="Your reasoning for why this search is important to the query.")
    query: str = Field(description="The search term to use for the web search.")


class WebSearchPlan(BaseModel):
    searches: list[WebSearchItem] = Field(description="A list of web searches to perform to best answer the query.")


class ReportData(BaseModel):
    short_summary: str = Field(description="A short 2-3 sentence summary of the findings.")
    markdown_report: str = Field(description="The final report")
    follow_up_questions: list[str] = Field(description="Suggested topics to research further")


# ---------------------------------------------------------------------------
# Agent 1: Search Agent (hosted WebSearchTool, forced to use it every time)
# ---------------------------------------------------------------------------

SEARCH_INSTRUCTIONS = """
You are a research assistant. Given a search term, you search the web for that term and
produce a concise summary of the results. The summary must 2-3 paragraphs and less than 300 words.
Capture the main points and be succinct. Reply only with the summary.
"""

search_agent = Agent(
    name="Search Agent",
    instructions=SEARCH_INSTRUCTIONS,
    tools=[WebSearchTool()],
    model=MODEL_NAME,
    model_settings=ModelSettings(tool_choice="required"),
)


# ---------------------------------------------------------------------------
# Agent 2: Planner Agent (returns a WebSearchPlan)
# ---------------------------------------------------------------------------

PLANNER_INSTRUCTIONS = f"""
You are a research assistant. Given a user query, come up with a set of web searches
to perform to best answer the query. Output {HOW_MANY_SEARCHES} terms to query for.
"""

planner_agent = Agent(
    name="Planner Agent",
    instructions=PLANNER_INSTRUCTIONS,
    model=MODEL_NAME,
    output_type=WebSearchPlan,
)


# ---------------------------------------------------------------------------
# Agent 3: Writer Agent (returns ReportData)
# ---------------------------------------------------------------------------

WRITER_INSTRUCTIONS = """
You are a senior researcher tasked with writing a cohesive report for a research query.
You will be provided with the original query, and some research.
Generate a comprehensive report based on the research and the query.
The final output should be in markdown format, and it should be lengthy and detailed. Aim
for 5-10 pages of content, at least 1000 words.
"""

writer_agent = Agent(
    name="Writer Agent",
    instructions=WRITER_INSTRUCTIONS,
    model=MODEL_NAME,
    output_type=ReportData,
)


# ---------------------------------------------------------------------------
# Agent 4: Email Agent (calls our send_email_tool)
# ---------------------------------------------------------------------------

@function_tool
def send_email_tool(subject: str, text_body: str, html_body: str) -> str:
    """
    Send out an email with the given subject and body to all sales prospects

    Args:
        subject: The subject of the email
        text_body: The body of the email as plain text
        html_body: The HTML body of the email
    """
    if USE_EMAIL:
        send_email(subject, text_body, html_body)
    else:
        push(f"Subject: {subject}\n\n{text_body}")
    return "Email sent successfully"


EMAIL_INSTRUCTIONS = """
You are provided with a detailed report. Use your tool to send an email, converting the report into
a clean, well presented HTML email with an appropriate subject line.
"""

email_agent = Agent(
    name="Email Agent",
    instructions=EMAIL_INSTRUCTIONS,
    tools=[send_email_tool],
    model=MODEL_NAME,
)


# ---------------------------------------------------------------------------
# Orchestration: one Runner.run() per step
# ---------------------------------------------------------------------------

async def plan_searches(query: str) -> WebSearchPlan:
    print("Planning searches...")
    result = await Runner.run(planner_agent, f"Query: {query}")
    print(f"Will perform {len(result.final_output.searches)} searches")
    return result.final_output


async def search(item: WebSearchItem) -> str:
    input_message = f"Search term: {item.query}\nReason for searching: {item.reason}"
    result = await Runner.run(search_agent, input_message)
    return result.final_output


async def run_searches(query: str) -> list[str]:
    plan = await plan_searches(query)
    results = await asyncio.gather(*(search(item) for item in plan.searches))
    print("Finished searching")
    return results


async def write_report(query: str, search_results: list[str]) -> ReportData:
    print("Thinking about report...")
    input_message = f"Original query: {query}\nSummarized search results: {search_results}"
    result = await Runner.run(writer_agent, input_message)
    print("Finished writing report")
    return result.final_output


async def send_report_email(report: ReportData) -> str:
    print("Writing email...")
    result = await Runner.run(email_agent, report.markdown_report)
    print("Email sent")
    return result.final_output


async def main(query: str = QUERY) -> ReportData:
    with trace("Research trace"):
        print("Starting research...")
        search_results = await run_searches(query)
        report = await write_report(query, search_results)
        await send_report_email(report)
        print("Hooray!")

    print("\n" + report.short_summary)
    print("\nFollow-up questions:")
    for question in report.follow_up_questions:
        print(f"- {question}")
    print("\nTrace: https://platform.openai.com/traces")
    return report


if __name__ == "__main__":
    asyncio.run(main())
