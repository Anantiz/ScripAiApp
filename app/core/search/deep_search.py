from datetime import datetime
import os

from utils.logger import Logger, DEBUG_ENVIRONMENT, DUMP_LOGS_DIR
from core.dtype import ScriptGenInput


from core.search.research import ResearchResults
from core.search.query_generator import SearchQueryGenerator
from core.pipeline.pipeline import PipelineState, StageProcessor, PipelineStage

class DeepSearchProcessor(StageProcessor):
    """Handles Stage 1: Deep Search and Research"""

    stage: PipelineStage = PipelineStage.DEEP_SEARCH

    @classmethod
    async def process(cls, pipeline_state: PipelineState, max_queries: int = 5, max_materials: int = 50):
        """Execute deep search pipeline"""
        script_input: ScriptGenInput = pipeline_state.script_input

        query_generator = SearchQueryGenerator()
        queries = query_generator.generate_diverse_queries(
            script_input=script_input,
            max_queries=max_queries,
        )

        # Update pipeline state with research results
        pipeline_state.research_results = await ResearchResults.research(
            queries,
            pipeline_state.script_input.user_sources,
            max_materials=max_materials,
            job_id=pipeline_state.job_id
        )


        if DEBUG_ENVIRONMENT:
            # Log all materials in a dedicated file
            file_name = f"{DUMP_LOGS_DIR}/deep_search_{pipeline_state.job_id}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
            try:
                os.makedirs(os.path.dirname(file_name), exist_ok=True)
                with open(file_name, 'w') as f:
                    for material in pipeline_state.research_results.materials:
                        f.write(f"{material}\n\n")
            except Exception as e:
                Logger.error(f"Failed to write materials log to {file_name}: {e}", job_id=pipeline_state.job_id)

        pipeline_state.complete_stage(cls.stage)
