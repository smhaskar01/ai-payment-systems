from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters
from typing import List
import os


def _get_mcp_tools():
    """
    Connect to the Payment Transaction MCP Server via stdio
    and return its tools for use by CrewAI agents.
    """
    server_params = StdioServerParameters(
        command="uv",
        args=[
            "run", "python", "-m", "fraud_detection_ai.mcp_server"
        ],
        env={**os.environ},
    )
    adapter = MCPServerAdapter(server_params)
    return adapter


@CrewBase
class FraudDetectionAi():
    """
    AI Fraud Detection & Payment Monitoring System

    Three-agent sequential pipeline:
      1. Transaction Analyst  — fetches & examines the payment via MCP tools
      2. Pattern Detector     — fetches history & checks behavioral anomalies
      3. Fraud Risk Assessor  — synthesizes findings into a risk verdict
    """

    agents: List[BaseAgent]
    tasks: List[Task]

    def _get_llm(self) -> LLM:
        return LLM(model="gpt-4o", temperature=0.1)

    @agent
    def transaction_analyst(self) -> Agent:
        mcp_adapter = _get_mcp_tools()
        return Agent(
            config=self.agents_config['transaction_analyst'],
            llm=self._get_llm(),
            tools=mcp_adapter.tools,
            verbose=True,
            max_iter=5,
        )

    @agent
    def pattern_detector(self) -> Agent:
        mcp_adapter = _get_mcp_tools()
        return Agent(
            config=self.agents_config['pattern_detector'],
            llm=self._get_llm(),
            tools=mcp_adapter.tools,
            verbose=True,
            max_iter=5,
        )

    @agent
    def fraud_risk_assessor(self) -> Agent:
        return Agent(
            config=self.agents_config['fraud_risk_assessor'],
            llm=self._get_llm(),
            verbose=True,
            max_iter=3,
        )

    @task
    def analyze_transaction_task(self) -> Task:
        return Task(
            config=self.tasks_config['analyze_transaction_task'],
        )

    @task
    def detect_patterns_task(self) -> Task:
        return Task(
            config=self.tasks_config['detect_patterns_task'],
        )

    @task
    def assess_fraud_risk_task(self) -> Task:
        return Task(
            config=self.tasks_config['assess_fraud_risk_task'],
            output_file='fraud_report.json',
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
