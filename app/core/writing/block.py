import json
from datetime import datetime
from dataclasses import dataclass, field

from core.dtype import BlockCategory, TakeType
from core.search.materials import Material

from typing import List, Dict, Any, TYPE_CHECKING, Type
if TYPE_CHECKING:
    pass  # Placeholder for type checking imports

class Block:

    default_block_type_rules = (
        "CRITICAL WARNING: ANY OUTPUT OTHER THAN PURE JSON WILL RESULT IN IMMEDIATE SYSTEM FAILURE\n\n"
        "You are a text variation generator. Your ONLY function is to create variations of the input prompt.\n\n"
        "RULES (VIOLATION = TERMINATION):\n- Generate variations that are semantically similar but lexically different\n"
        "- Each variation must have distinct wording, phrasing, and structural approach\n"
        "- Content is for script integration - ignore standalone quality concerns\n\n"
        "OUTPUT REQUIREMENTS (NON-NEGOTIABLE):\n- JSON format ONLY - no exceptions\n"
        "- Zero explanations, comments, context, or metadata\n- No greetings, formalities, or acknowledgments\n"
        "- No markdown formatting or code blocks\n- Raw JSON string only\n\n"
        'FORMAT TEMPLATE:\n[{"text": "variation 1 content"}, {"text": "variation 2 content"}, {"text": "variation N content"}]\n\n'
        "WARNING: Any deviation from pure JSON output will trigger immediate failure protocols. "
        "WARNING: You must professionally escape every characters within strings that would break JSON formatting"
        ", including characters such as quotes backslashes and brackets.\n\n"
        "Your response must begin with '[' and end with ']' - nothing else permitted.\n\n"
        "FAILURE TO COMPLY = SYSTEM SHUTDOWN"
    )

    custom_block_type_rules = "" # To be overridden in subclasses

    def __init__(self, category:BlockCategory=None, content:str="", take_type: TakeType = TakeType.BALANCED, source_materials:List[Material]=None):
        self.category: BlockCategory = category
        self.content: str = content

        self.take_type: TakeType = take_type
        self.source_materials: List[Material] = source_materials or list()
        self.quality_score: float = 0.0
        self.created_at: datetime = datetime.now()

    def __str__(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    def light_str(self) -> str:
        """
        Generate a lightweight string representation.
        This is useful for quick logging.
        """
        return f"{self.category.value} - {self.take_type.value if self.take_type else 'N/A'}: {self.get_content()[:30]}..."

    def to_dict(self) -> dict:
        """
        Convert the block to a dictionary representation.
        This is useful for serialization or storage.
        """
        return {
            "category": self.category.name,
            "take_type": self.take_type.name if self.take_type else None,
            "content": self.content,
            "quality_score": self.quality_score,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S")
        }

    def add_material(self, material: Material) -> None:
        self.source_materials.append(material)

    def get_content(self) -> str:
        if self.content is not None:
            return self.content
        return "N/A"

    def get_sources(self) -> list:
        return self.source_materials

    def get_context_summary(self) -> str:
        """
        Generate a summary of the block's context.
        This should be overridden in subclasses if needed.
        """
        return f"Block of type {self.category.value} with take {self.take_type} and text length {len(self.content)}"

    def get_llm_context(self) -> str:
        """
        Carefull: This is not the same as get_llm_prompt_xxx methods !
        Generate a condensed context string for LLM usage.
        This should be overridden in subclasses if needed.
        """
        return f"{{\"block\": {self.to_dict()}}}"

    @classmethod
    def get_llm_gen_prompt(cls, n=2) -> str:
        """
        Generate the LLM prompt for this block.
        This should be overridden in subclasses if needed.
        """
        return f"{cls.default_block_type_rules}\n{cls.custom_block_type_rules}\nYou must generate {n} variations.\n"

class HookBlock(Block):
    """ A hook to catch attention """

    custom_block_type_rules = (
        "Create a compelling hook for a script using proven storytelling techniques.\n"
        "Here are the rules and methods you must follow for a successful hook:\n\n"

        "CORE REQUIREMENTS:\n"
        "- Must capture attention within the first 3-5 seconds\n"
        "- Should create immediate curiosity, surprise, or contradiction\n"
        "- Must align sound, visuals, text, and effects for maximum impact\n"
        "- Ensure complete comprehension - any confusion loses attention\n\n"

        "STORYTELLING METHODS TO USE:\n\n"

        "1. THE PROPHET (Le Devin):\n"
        "Choose the method that best fits your content and write scripts that:\n"
        "- Use visual language that's easy to film/edit\n"
        "- Include natural pauses for visual emphasis\n"
        "- Reference specific visual elements the audience should notice\n"
        "- Create clear 'visual moments' that support the spoken hook\n"
        "- Promise visual payoff that keeps viewers watching\n"
        "- Contrast present vs future: 'This will forever change how you...'\n"
        "- Structure: Current situation → Future transformation → Teaser statement\n"
        "- Examples: 'This device will revolutionize cooking forever'\n\n"

        "2. THE EXPERIMENTER (L'Expérimentateur):\n"
        "- Show peer-to-peer discovery: 'I used to do X, found Y, now I do Z'\n"
        "- Structure: Old method → New discovery → Transformed approach\n"
        "- Examples: 'My video looks weird because you don't see a camera...'\n\n"

        "3. THE TEACHER (Le Professeur):\n"
        "- Take authoritative position: 'You're failing at this → I found the solution → Let me show you'\n"
        "- Structure: Identify problem → Present expertise → Promise guidance\n"
        "- Examples: 'I built a brand and made 20k sales using this method...'\n\n"

        "4. THE INVESTIGATOR (L'Enquêteur):\n"
        "- Reveal hidden knowledge: 'You don't know this → I'll show you → Now you'll know'\n"
        "- Structure: Hidden fact → Promise revelation → Tease the unknown\n"
        "- Examples: 'Japan generates thousands per second just from people walking...'\n\n"

        "5. THE CHALLENGER (La Contradiction):\n"
        "- Challenge beliefs: 'You think X, but that's wrong, it's actually Y'\n"
        "- Structure: Common belief → Direct contradiction → Alternative truth\n"
        "- Examples: 'You think you know this character, but you don't know the tragic truth...'\n\n"

        "6. THE MAGICIAN (Le Magicien):\n"
        "- Add attention-grabbing phrases: 'Watch this guy', 'Look at this crazy thing', 'Check this out'\n"
        "- Use with other methods for instant visual engagement\n\n"

        "ENHANCED OPENING EXAMPLES WITH VISUAL CUES:\n"
        "- 'Look at this guy [VISUAL: Subject on screen] - he makes millions doing THIS [VISUAL: Show action]'\n"
        "- 'You see this device? [VISUAL: Hold up product] It just changed everything about...'\n"
        "- 'Watch what happens [VISUAL: Setup scene] when I do this one thing [VISUAL: Demonstrate]'\n"
        "- 'This number [ON-SCREEN TEXT: $50,000] is what most people think, but the reality [ON-SCREEN TEXT: $2.4M] is...'\n"
        "- 'Everyone does it this way [VISUAL: Common method], but here's what actually works [VISUAL: Better method]'\n\n"

        "SCRIPT WRITING FOR VISUAL ALIGNMENT:\n"
        "Since eyes process 100x faster than ears, your script must account for visual-audio synchronization:\n"
        "- Include [VISUAL CUE] directions in your script for key moments\n"
        "- Write dialogue that directly describes or references what should be shown\n"
        "- Use concrete, visual language that translates easily to screen\n"
        "- Indicate timing with [PAUSE], [BEAT], or [HOLD] for visual emphasis\n"
        "- Specify [ON-SCREEN TEXT] suggestions that reinforce spoken words\n"
        "- Note [SOUND EFFECT] or [MUSIC CUE] recommendations\n\n"

        "SCRIPT FORMAT REQUIREMENTS:\n"
        "- Write spoken dialogue that paints a clear visual picture\n"
        "- Include parenthetical directions: (showing phone screen), (pointing at chart)\n"
        "- Use specific, concrete nouns instead of abstract concepts\n"
        "- Write dialogue that naturally cues the viewer to look for visual proof\n"
        "- End sentences with visual 'reveals': '...and THIS is what happened'\n"
        "- Use present tense for immediacy: 'Look at this' vs 'I'm going to show you'\n\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.HOOK, content, take_type, source_materials)

class IntroBlock(Block):
    """ An intro that lays the term for what is to come """

    custom_block_type_rules = (
        "Create an introduction for a script.\n"
        "Here are the rules you must follow for a successful intro:\n"
        "- It should set up the context and establish what the audience will learn or experience.\n"
        "- It should be clear and informative, building on the hook's momentum.\n"
        "- It should outline the scope or main points that will be covered.\n"
        "- Use transitional language that connects smoothly from the hook.\n"
        "- Keep it concise but comprehensive enough to orient the viewer.\n"
        "- Establish credibility or relevance of the topic to the audience.\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.INTRO, content, take_type, source_materials)

class FactsBlock(Block):
    """
    A Facts block is there to present information
    """

    custom_block_type_rules = (
        "Create a facts section for a script.\n"
        "Here are the rules you must follow for presenting facts effectively:\n"
        "- Present information clearly and accurately based on source materials.\n"
        "- Structure facts in a logical, easy-to-follow sequence.\n"
        "- Use specific examples, statistics, or evidence to support claims.\n"
        "- Make complex information accessible without oversimplifying.\n"
        "- Maintain engagement while being informative - avoid dry recitation.\n"
        "- Use transitional phrases to connect different facts smoothly.\n"
        "- Include relevant context that helps viewers understand the significance.\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.FACTS, content, take_type, source_materials)

class ConclusionBlock(Block):
    """ Conclude or clause a subject there """

    custom_block_type_rules = (
        "Create a conclusion for a script.\n"
        "Here are the rules you must follow for an effective conclusion:\n"
        "- Summarize the key points or main takeaways clearly.\n"
        "- Provide closure while reinforcing the most important message.\n"
        "- Connect back to the original hook or thesis when appropriate.\n"
        "- Leave the audience with a memorable final thought or insight.\n"
        "- Use decisive, confident language that signals completion.\n"
        "- Avoid introducing new information - focus on synthesis and reflection.\n"
        "- Create a satisfying sense of resolution for the viewer.\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.CONCLUSION, content, take_type, source_materials)

class OpeningBlock(Block):
    """ Open to new topics, speculation or a continuation to keep the tension """

    custom_block_type_rules = (
        "Create an opening section for a script that transitions to new topics.\n"
        "Here are the rules you must follow for an effective opening:\n"
        "- Introduce new angles, perspectives, or related topics smoothly.\n"
        "- Maintain narrative tension and viewer curiosity.\n"
        "- Use speculative language when appropriate (\"What if...\", \"Consider this...\").\n"
        "- Create bridges between different sections or ideas.\n"
        "- Keep the momentum moving forward while expanding the scope.\n"
        "- Pose questions or scenarios that invite continued engagement.\n"
        "- Signal to the audience that there's more interesting content ahead.\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.OPENING, content, take_type, source_materials)

class TakeBlock(Block):
    """ A personal take on a subject, usually with a strong opinion """

    custom_block_type_rules = (
        "Create a personal take or opinion section for a script.\n"
        "Here are the rules you must follow for an effective take:\n"
        "- Present a clear, well-reasoned personal perspective or opinion.\n"
        "- Use confident, assertive language that conveys conviction.\n"
        "- Support opinions with logical reasoning or evidence when possible.\n"
        "- Acknowledge complexity while maintaining a clear stance.\n"
        "- Use first-person language or direct statements of belief.\n"
        "- Make the perspective engaging and thought-provoking.\n"
        "- Distinguish clearly between facts and personal interpretation.\n"
        "- Invite the audience to consider or debate the viewpoint presented.\n"
    )

    def __init__(self, content:str="", take_type: TakeType = None, source_materials:List[Material]=None):
        super().__init__(BlockCategory.TAKE, content, take_type, source_materials)

BLOCK_TYPE_TO_CLASS_MAP: Dict[BlockCategory, Type[Block]] = {
    BlockCategory.HOOK: HookBlock,
    BlockCategory.INTRO: IntroBlock,
    BlockCategory.FACTS: FactsBlock,
    BlockCategory.CONCLUSION: ConclusionBlock,
    BlockCategory.OPENING: OpeningBlock,
    BlockCategory.TAKE: TakeBlock,
}
"""Get the class reference for each subclass of Block by its category"""

def create_block(block_type: BlockCategory, content:str="", take_type: TakeType = None, source_materials:List[Material]=None) -> Block:
    """
    Factory function to create a block of the specified type.
    :param block_type: The type of block to create.
    :param content: The content for the block.
    :param take_type: Optional take type for the block.
    :param source_materials: Optional source materials for the block.
    :return: An instance of the specified block type.
    """
    if block_type not in BLOCK_TYPE_TO_CLASS_MAP:
        raise ValueError(f"Unknown block type: {block_type}")

    block_class = BLOCK_TYPE_TO_CLASS_MAP[block_type]
    return block_class(content=content, take_type=take_type, source_materials=source_materials)


@dataclass
class BlockPool:
    """Collection of all generated content variations"""
    blocks: Dict[BlockCategory, List[Block]] = field(default_factory=dict)
    generation_context: Dict[str, Any] = field(default_factory=dict)  # What informed generation
    research_summary: str = ""  # Condensed research for LLM context

    def add(self, block: Block) -> None:
        """Add a block to the pool"""
        if block.category not in self.blocks:
            self.blocks[block.category] = []
        self.blocks[block.category].append(block)

    def is_empty(self) -> bool:
        """Check if the pool is empty"""
        return all(len(variations) == 0 for variations in self.blocks.values())

    def get_variation_matrix(self) -> str:
        """Get formatted overview of all blocks for LLM synthesis"""
        matrix = []
        for category, blocks in self.blocks.items():
            matrix.append(f"\n{category.value.upper()}:")
            for block in blocks:
                matrix.append(block.light_str())
        return json.dumps(matrix, indent=2)

    def get_llm_context(self) -> str:
        """Get a condensed context string for LLM usage"""
        context = []
        for category, blocks in self.blocks.items():
            context.append(f"{category.value.upper()} ({len(blocks)} blocks):")
            for block in blocks:
                context.append(f"- {block.get_llm_context()}")
        return "\n".join(context)
