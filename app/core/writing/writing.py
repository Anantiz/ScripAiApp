# Safe Internal dependency imports
from core.dtype import BlockCategory, TakeType
from apis.llm_jobs import chat_once, AnthropicAIModels
from utils.logger import Logger, DEBUG_ENVIRONMENT, DUMP_LOGS_DIR
from utils.json_helper import json_extract_from_string

# Other Internal Dependencies (be careful with these)
from core.writing.block import Block, BlockPool, BLOCK_TYPE_TO_CLASS_MAP
from core.pipeline.pipeline import PipelineState, PipelineStage, StageProcessor


# External Dependencies (safe to import)
import json
import asyncio
import traceback
from datetime import datetime
from typing import List, Type, TYPE_CHECKING
if TYPE_CHECKING:
    pass

class ContentGenerationProcessor(StageProcessor):
    """Handles Stage 2: Content Variation Generation"""

    stage = PipelineStage.CONTENT_GENERATION

    def __init__(self):
        super().__init__()
        self.dependencies = [PipelineStage.DEEP_SEARCH]

    @classmethod
    async def _generate_llm_content(cls, block_category: BlockCategory, pipeline_state: PipelineState, user_prompt: str) -> str:
        """Generate content using LLM for a specific block category"""
        block_cls: Type[Block] = BLOCK_TYPE_TO_CLASS_MAP[block_category]
        prompt = {
            'system': f"{pipeline_state.script_input._root_base_prompt}\n{block_cls.get_llm_gen_prompt(n=2)}",
            'user': user_prompt,
        }
        job_id = pipeline_state.job_id

        Logger.info(f"Content generation: generating content for block {block_category.name}", job_id=job_id)
        output: str = await chat_once(prompt, model=AnthropicAIModels.CHEAP)
        Logger.info(f"Content generation: received output for block {block_category.name}", job_id=job_id)

        return output

    @classmethod
    def _parse_llm_output(cls, output: str, block_category: BlockCategory, job_id: str) -> List[str]:
        """Parse LLM output and extract content variations"""
        try:
            parsed_output: dict = json_extract_from_string(output)
            Logger.debug(f"Content generation: parsed output for block {block_category.name}: {parsed_output}", job_id=job_id)

            if not isinstance(parsed_output, list):
                parsed_output = [parsed_output]

            variations = []
            for variation in parsed_output:
                Logger.debug(f"Content generation: Pre process {block_category.name}: {variation}", job_id=job_id)

                if isinstance(variation, dict):
                    try:
                        variation = variation.get('text', str(variation))
                    except KeyError:
                        Logger.error(f"Content generation: Key 'text' not found in variation for block {block_category.name}: {variation}", job_id=job_id)
                        variation = str(variation)
                elif not isinstance(variation, str):
                    Logger.error(f"Content generation: Invalid variation type for block {block_category.name}: {type(variation)}. Expected str or dict.", job_id=job_id)
                    variation = str(variation)

                variations.append(variation)

            return variations

        except json.JSONDecodeError as e:
            Logger.error(f"Content generation: JSON decode error for block {block_category.name}: {e}", job_id=job_id)
            # LLM returned a wrong format, use it raw as a fallback
            return [output]

    @classmethod
    def _create_blocks_from_variations(cls, variations: List[str], block_category: BlockCategory,
                                    take_type: TakeType, pipeline_state: PipelineState) -> None:
        """Create Block objects from content variations and add to pool"""
        block_cls: Type[Block] = BLOCK_TYPE_TO_CLASS_MAP[block_category]
        job_id = pipeline_state.job_id

        for variation in variations:
            Logger.debug(f"Content generation: processing variation for block {block_category.name}: {variation}", job_id=job_id)
            block = block_cls(content=variation, take_type=take_type)
            Logger.debug(f"Content generation: created block {block_category.name} with content: {block.content}", job_id=job_id)
            pipeline_state.content_pool.add(block)

    @classmethod
    async def _process_single_block(cls, block_category: BlockCategory, take_type: TakeType,
                                user_prompt: str, pipeline_state: PipelineState) -> None:
        """Process a single block category - generate content and create blocks"""
        job_id = pipeline_state.job_id

        try:
            # Validate block category
            if block_category not in BLOCK_TYPE_TO_CLASS_MAP:
                Logger.error(f"Content generation: block category {block_category.name} not found in BLOCK_TYPE_TO_CLASS_MAP", job_id=job_id)
                return

            # Generate content using LLM
            output = await cls._generate_llm_content(block_category, pipeline_state, user_prompt)

            # Parse the output into variations
            variations = cls._parse_llm_output(output, block_category, job_id)

            # Create blocks from variations
            cls._create_blocks_from_variations(variations, block_category, take_type, pipeline_state)

        except KeyError as e:
            Logger.error(f"Content generation: Key error in output for block {block_category.name}: {e}", job_id=job_id)
        except Exception as e:
            Logger.error(f"Content generation: failure in generating content for block {block_category.name}: {e}", job_id=job_id)
            Logger.error(f"Content generation: traceback: {traceback.format_exc()}", job_id=job_id)

    @classmethod
    def _prepare_processing_tasks(cls, pipeline_state: PipelineState, user_prompt: str) -> List[asyncio.Task]:
        """Prepare async tasks for processing all block categories"""
        task_list = []

        for block_category in pipeline_state.script_input.architecture:
            task = asyncio.create_task(
                cls._process_single_block(
                    block_category,
                    pipeline_state.script_input.take_type,
                    user_prompt,
                    pipeline_state
                )
            )
            task_list.append(task)

        return task_list

    @classmethod
    async def process(cls, pipeline_state: PipelineState) -> PipelineState:
        """
        Execute content generation pipeline.
        - Populates `content_pool` with generated blocks based on the script input architecture.
        """
        if pipeline_state.research_results.is_empty():
            Logger.error("Content generation: No research results available. Cannot generate content.", job_id=pipeline_state.job_id)
            raise ValueError("No research results available for content generation.")

        # Ensure content pool is initialized
        pipeline_state.content_pool = BlockPool()

        # Get user prompt for this stage
        user_prompt = pipeline_state.get_userrole_prompt(PipelineStage.CONTENT_GENERATION)

        # Prepare async tasks for all block categories
        task_list = cls._prepare_processing_tasks(pipeline_state, user_prompt)

        # Execute all tasks concurrently
        await asyncio.gather(*task_list)

        if DEBUG_ENVIRONMENT:
            # Dump content pool to file for debugging
            dump_path = f"{DUMP_LOGS_DIR}/{pipeline_state.job_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_content_pool.json"
            Logger.debug(f"Content generation: dumping content pool to {dump_path}", job_id=pipeline_state.job_id)
            with open(dump_path, 'w') as f:
                json.dump(pipeline_state.content_pool.get_variation_matrix(), f, indent=2)

        # Mark stage as complete
        pipeline_state.complete_stage(cls.stage)

        return pipeline_state