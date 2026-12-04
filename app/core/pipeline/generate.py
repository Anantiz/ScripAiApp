from utils.logger import Logger
from core.dtype import ScriptGenInput

from core.pipeline.pipeline import PipelineState, PipelineStage
from core.search.deep_search import DeepSearchProcessor
from core.writing.writing import ContentGenerationProcessor
from core.writing.synthesis import MasterSynthesisProcessor

async def pipeline_generate(script_input: ScriptGenInput) -> str:
    """Example of how the pipeline would be orchestrated"""

    # Initialize pipeline
    pipeline_state = PipelineState(script_input=script_input)
    Logger.debug(f"New pipeline with : {pipeline_state.script_input}", job_id=pipeline_state.job_id)

    pipeline_state.complete_stage(PipelineStage.INPUT_VALIDATION)

    # Stage 1: Deep Search
    await DeepSearchProcessor.process(pipeline_state, max_queries=5, max_materials=50)

    # Stage 2: Content Generation
    await ContentGenerationProcessor.process(pipeline_state)

    # Stage 3: Master Synthesis (reserved for later)
    await MasterSynthesisProcessor.process(pipeline_state)

    Logger.info3(f"Execution Summary: {pipeline_state.get_execution_summary()}", job_id=pipeline_state.job_id)

    return pipeline_state.final_script