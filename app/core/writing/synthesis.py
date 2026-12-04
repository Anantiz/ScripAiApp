
# Safe Internal dependency imports
from apis.llm_jobs import chat_once, AnthropicAIModels
from utils.logger import Logger

# Other Internal Dependencies (be careful with these)
from core.pipeline.pipeline import PipelineState, PipelineStage, StageProcessor

# External Dependencies (safe to import)
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    pass

class MasterSynthesisProcessor(StageProcessor):
    """Handles Stage 3: Master Synthesis of Content Variations"""

    synthesis_prompt = (
        "You are an expert scriptwriter. Your task is to synthesize the provided content variations into a single coherent and engaging script. "
        "Ensure that the final script maintains the original theme and style, while integrating the best elements from each variation. "
        "REMEMBER AT ALL TIMES: The script should be adapted to a modern online audience for short video content, "
        "such as YouTube-Shorts, TikToks, or Instagram-reels. "
        "Focus on clarity, flow, and audience engagement."
        "YOU MUST BE VERY PICKY ABOUT THE CONTENT YOU CHOOSE TO INCLUDE, "
        "ONLY SELECT THE BEST IDEAS AND EXPRESSIONS FROM THE VARIATIONS. "
        "DO NOT JUST MERGE THEM TOGETHER, BUT CREATE A NEW SCRIPT THAT IS BETTER THAN THE SUM OF ITS PARTS."
        "IF THE SCRIPT IS OVERLY LONG OR DISHONEST IN ENERGY YOU WILL BE FIRED. "
    )

    stage = PipelineStage.MASTER_SYNTHESIS

    def __init__(self):
        super().__init__()
        self.dependencies = [PipelineStage.CONTENT_GENERATION]

    @classmethod
    async def process(cls, pipeline_state: PipelineState):
        """
        Execute master synthesis pipeline.
        - Synthesizes content variations into a coherent script.
        """
        job_id = pipeline_state.job_id

        prompt = {
            'system': f"{pipeline_state.script_input._root_base_prompt}\n{cls.synthesis_prompt}",
            'user': pipeline_state.get_userrole_prompt(PipelineStage.MASTER_SYNTHESIS)
        }

        try:
            # # PREMIUM_PRO_PLUS_DELUXE_ULTIMATE_EDITION: https://i.imgflip.com/2g5btj.jpg?a485856
            # script = await chat_once(prompt, model=AnthropicAIModels.PREMIUM_PRO_PLUS_DELUXE_ULTIMATE_EDITION)
            script = await chat_once(prompt, model=AnthropicAIModels.CHEAP)
            pipeline_state.final_script = script
            pipeline_state.save_script()
        except Exception as e:
            Logger.error(f"Master synthesis failed: {e}", job_id=job_id)
            return pipeline_state
        else:
            Logger.info("Master synthesis completed.", job_id=job_id)

        pipeline_state.complete_stage(cls.stage)