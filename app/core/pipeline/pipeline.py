from core.dtype import ScriptGenInput
from utils.logger import Logger

import os
import time
from datetime import datetime
from enum import Enum, auto
from dataclasses import dataclass, field
from typing import List, Optional, Dict, TYPE_CHECKING
if TYPE_CHECKING:
    from core.writing.block import BlockPool
    from core.search.research import ResearchResults

class PipelineStage(Enum):
    """Pipeline execution stages"""
    START = auto()  # Initial stage, not used in processing
    INPUT_VALIDATION = auto()
    DEEP_SEARCH = auto()
    CONTENT_GENERATION = auto()
    MASTER_SYNTHESIS = auto()
    QUALITY_ASSURANCE = auto()
    COMPLETE = auto()


@dataclass
class PipelineState:
    """Tracks pipeline execution state and intermediate results"""
    # Stage 0: Initial input data
    script_input: ScriptGenInput

    # Stage 1: Research outputs
    research_results: Optional['ResearchResults'] = None
    # Stage 2: Generated content variations
    content_pool: Optional['BlockPool'] = None
    # Stage 3: Final script after synthesis
    final_script: Optional[str] = ""


    last_completed_stage: PipelineStage = PipelineStage.START                      # This fiels Refers to the latest completed stage
    # Execution metadata
    stage_timings: Dict[PipelineStage, float] = field(default_factory=lambda: {PipelineStage.START: time.time()})
    job_id: int = field(default_factory=lambda: int(time.time() % 1e6))  # Unique ID for logging and retrieval

    def complete_stage(self, stage: PipelineStage) -> None:
        """Move to next pipeline stage; The argument is the stage that just got completed"""
        if self.last_completed_stage == PipelineStage.COMPLETE:
            raise ValueError("Pipeline is already complete. Cannot complete any more stages.")
        if stage != PipelineStage(self.last_completed_stage.value + 1):
            raise ValueError(f"Cannot complete stage {stage.name} - current stage is {self.last_completed_stage.name}")
        Logger.info2(f"Completing stage: {stage.name} at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", job_id=self.job_id)
        self.stage_timings[stage] = time.time()  # Record the time when the stage was completed
        self.last_completed_stage = stage

    def get_execution_summary(self) -> str:
        """Get summary of pipeline execution"""
        durations = []
        stage_names = []
        prev_time = None

        for stage, current_time in self.stage_timings.items():
            if stage == PipelineStage.COMPLETE:
                break
            if stage == PipelineStage.START:
                prev_time = current_time
                continue
            duration = current_time - prev_time
            durations.append(duration)
            stage_names.append(stage.name)
            prev_time = current_time

        total_time = sum(durations)
        individual_times = [f"{name}: {dur:.2f}s" for name, dur in zip(stage_names, durations)]
        individual_times = ", ".join(individual_times)

        return f"""\
        Pipeline Status: {self.last_completed_stage.name}
        Total Execution Time: {total_time:.2f}s
        Stage Times: {individual_times}
        Materials Collected: {len(self.research_results.materials)}
        """

    def get_userrole_prompt(self, stage: PipelineStage) -> str:
        """Construct `user` prompt for the stage being processed"""
        if self.script_input is None:
            return ""
        if stage == PipelineStage.DEEP_SEARCH:
            return f"Search for materials related to: {self.script_input.general_theme}"
        elif stage == PipelineStage.CONTENT_GENERATION:
            data = self.research_results.get_llm_context()
            if not data:
                raise ValueError("No research results available for content generation.")
            return f"Follow system instructions, use the gathered materials to generate novel content:\n{data}"
        elif stage == PipelineStage.MASTER_SYNTHESIS:
            if self.content_pool is None:
                raise ValueError("Content pool is empty. Cannot synthesize content.")
            elif self.content_pool.is_empty():
                Logger.error("Content pool is empty. Cannot synthesize content.", job_id=self.job_id)
            data = self.content_pool.get_llm_context().strip()
            if not data:
                raise ValueError("No content variations available for synthesis.")
            return data
        else:
            raise ValueError(f"Unsupported stage for user prompt: {stage.name}")

    def save_script(self, filename: str = "final_script.txt") -> None:
        """Save the final script to a file"""
        if not self.final_script:
            raise ValueError("No final script available to save.")
        filename = f"scripts/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"
        # Ensure the scripts directory exists
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(self.final_script)
        Logger.info2(f"Final script saved to {filename}", job_id=self.job_id)


class StageProcessor:
    """Base class for pipeline stage processors"""

    def __init__(self):
        self.stage_name: str = ""
        self.dependencies: List[PipelineStage] = []

    async def process(self, pipeline_state: PipelineState) -> None:
        """Process this stage - to be implemented by subclasses"""

    def validate_dependencies(self, pipeline_state: PipelineState) -> bool:
        """Check if all dependencies are satisfied"""
        return all(pipeline_state.is_stage_complete(dep) for dep in self.dependencies)
