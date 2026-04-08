from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from typing import List


@CrewBase
class FraudDetectionAi():
    """
    AI Fraud Detection & Payment Monitoring System
    Multi-agent pipeline: transaction analysis -> pattern detection -> risk assessment
    """

    agents: List[BaseAgent]
    tasks: List[Task]

    def _get_llm(self) -> LLM:
        return LLM(model="gpt-4o", temperature=0.1)

    @agent
    def transaction_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config['transaction_analyst'],
            llm=self._get_llm(),
            verbose=True,
            max_iter=3,
        )

    @agent
    def pattern_detector(self) -> Agent:
        return Agent(
            config=self.agents_config['pattern_detector'],
            llm=self._get_llm(),
            verbose=True,
            max_iter=3,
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
        """
        Sequential pipeline:
        1. Transaction Analyst examines the payment
        2. Pattern Detector checks behavioral anomalies
        3. Fraud Risk Assessor produces the final verdict
        """
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
