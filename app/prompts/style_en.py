DURATION_SPECS = {
    "SHORT": {
        "target_seconds": 30,
        "word_count": "50-70 words",
        "pacing": "rapid-fire delivery",
        "structure": "single powerful point with immediate impact"
    },
    "MEDIUM": {
        "target_seconds": 60,
        "word_count": "90-120 words",
        "pacing": "steady, conversational flow",
        "structure": "hook + main point + conclusion"
    },
    "LONG": {
        "target_seconds": 80,
        "word_count": "130-170 words",
        "pacing": "detailed exploration with pauses",
        "structure": "hook + context + main argument + supporting points + call-to-action"
    }
}

AUDIENCE_PROFILES = {
    "GENERAL": {
        "knowledge_level": "assume no specialized knowledge",
        "language": "simple, accessible terminology",
        "references": "popular culture, everyday experiences",
        "pain_points": "time constraints, information overload"
    },
    "TECHNICAL": {
        "knowledge_level": "intermediate to advanced technical understanding",
        "language": "precise technical terminology, avoid oversimplification",
        "references": "industry standards, technical specifications, best practices",
        "pain_points": "implementation challenges, technical debt, scalability"
    },
    "BUSINESS": {
        "knowledge_level": "business-focused, ROI-aware",
        "language": "business terminology, metrics-focused",
        "references": "market trends, competitive advantage, case studies",
        "pain_points": "efficiency, profitability, risk management"
    },
    "CREATIVE": {
        "knowledge_level": "artistically inclined, innovation-focused",
        "language": "expressive, metaphorical, inspirational",
        "references": "artistic movements, creative processes, breakthrough innovations",
        "pain_points": "creative blocks, artistic expression, originality"
    },
    "GAMING": {
        "knowledge_level": "gaming culture and mechanics savvy",
        "language": "gaming terminology, achievement-oriented",
        "references": "popular games, gaming trends, community experiences",
        "pain_points": "skill improvement, competitive advantage, entertainment value"
    },
    "STUDENTS": {
        "knowledge_level": "learning-focused, knowledge-building",
        "language": "educational, progressive complexity",
        "references": "academic concepts, real-world applications, career relevance",
        "pain_points": "understanding complex topics, exam preparation, practical application"
    },
    "SCIENTIFIC": {
        "knowledge_level": "research-oriented, evidence-based",
        "language": "precise scientific terminology, hypothesis-driven",
        "references": "peer-reviewed research, methodologies, scientific consensus",
        "pain_points": "research validity, funding, publication pressure"
    },
    "POLARIZED": {
        "knowledge_level": "emotionally invested, strongly opinionated",
        "language": "acknowledging existing viewpoints, bridge-building",
        "references": "common ground, shared values, respected authorities",
        "pain_points": "feeling unheard, confirmation bias, tribal thinking"
    }
}

STYLE_DIRECTIVES = {
    "ENGAGING": {
        "opening": "start with a compelling hook that creates immediate curiosity",
        "narrative": "use storytelling techniques, personal anecdotes, or vivid scenarios",
        "emotion": "evoke emotional responses through relatable situations",
        "structure": "maintain narrative tension and payoff"
    },
    "INFORMATIVE": {
        "opening": "clearly state what the audience will learn or gain",
        "narrative": "present information in logical, digestible segments",
        "emotion": "focus on the satisfaction of understanding and knowledge gain",
        "structure": "use clear transitions and summary points"
    },
    "BALANCED": {
        "opening": "acknowledge the complexity and multiple perspectives of the topic",
        "narrative": "present different viewpoints fairly with equal consideration",
        "emotion": "maintain neutral tone while respecting all perspectives",
        "structure": "clearly delineate different viewpoints and find common ground"
    },
    "PERSUASIVE": {
        "opening": "establish credibility and present a clear position",
        "narrative": "build logical arguments with supporting evidence",
        "emotion": "appeal to values, aspirations, and rational self-interest",
        "structure": "problem → solution → benefits → call to action"
    },
    "ENTERTAINING": {
        "opening": "surprise, amuse, or delight the audience immediately",
        "narrative": "incorporate humor, unexpected twists, or playful elements",
        "emotion": "prioritize enjoyment and positive emotional experience",
        "structure": "maintain energy and surprise throughout"
    }
}

PLATFORM_REQUIREMENTS = {
    "TIKTOK": {
        "attention_span": "capture attention within first 2 seconds",
        "visual_cues": "assume strong visual elements, text overlays available",
        "pacing": "quick cuts, high energy, trend-aware",
        "engagement": "encourage comments, shares, duets - make it interactive"
    },
    "YOUTUBE_SHORTS": {
        "attention_span": "hook within first 3 seconds",
        "visual_cues": "vertical format, clear visual storytelling",
        "pacing": "YouTube algorithm optimized, encourage watch-through",
        "engagement": "drive subscriptions, comments, and related video watching"
    },
    "INSTAGRAM_REELS": {
        "attention_span": "visually appealing from frame one",
        "visual_cues": "aesthetic-focused, Instagram-native feel",
        "pacing": "smooth transitions, aesthetically pleasing flow",
        "engagement": "encourage saves, shares to stories, profile visits"
    }
}

TONE_GUIDELINES = {
    "FORMAL": {
        "vocabulary": "professional, precise, authoritative language",
        "sentence_structure": "complete, well-structured sentences",
        "perspective": "expert or institutional voice",
        "avoid": "slang, contractions, overly casual expressions"
    },
    "INFORMAL": {
        "vocabulary": "conversational, accessible, friendly language",
        "sentence_structure": "natural speech patterns, contractions welcome",
        "perspective": "peer-to-peer, relatable voice",
        "encourage": "colloquialisms, rhetorical questions, direct address"
    },
    "HUMOROUS": {
        "vocabulary": "playful, witty, timing-aware language",
        "sentence_structure": "setup and punchline structures, comedic timing",
        "perspective": "entertainer, observational comedian voice",
        "techniques": "wordplay, unexpected comparisons, relatable observations"
    },
    "SERIOUS": {
        "vocabulary": "respectful, weighty, considered language",
        "sentence_structure": "deliberate pacing, emphasis on important points",
        "perspective": "thoughtful expert, concerned advisor voice",
        "approach": "acknowledge gravity while remaining accessible"
    },
    "OPTIMISTIC": {
        "vocabulary": "positive, forward-looking, empowering language",
        "sentence_structure": "active voice, solution-focused framing",
        "perspective": "motivational guide, possibility-focused voice",
        "emphasis": "opportunities, potential, positive outcomes"
    }
}

def generate_style_prompt_en(
    duration: str = "MEDIUM",
    audience: str = "GENERAL",
    style: str = "ENGAGING",
    platform: str = "TIKTOK",
    tone: str = "INFORMAL"
) -> str:
    """Generate comprehensive LLM-friendly style prompt for script generation."""

    # Get specifications
    duration_spec = DURATION_SPECS.get(duration, DURATION_SPECS["MEDIUM"])
    audience_profile = AUDIENCE_PROFILES.get(audience, AUDIENCE_PROFILES["GENERAL"])
    style_directive = STYLE_DIRECTIVES.get(style, STYLE_DIRECTIVES["ENGAGING"])
    platform_req = PLATFORM_REQUIREMENTS.get(platform, PLATFORM_REQUIREMENTS["TIKTOK"])
    tone_guide = TONE_GUIDELINES.get(tone, TONE_GUIDELINES["INFORMAL"])

    prompt = f"""\
FORMAT REQUIREMENTS:
- Target Duration: {duration_spec['target_seconds']} seconds ({duration_spec['word_count']})
- Pacing: {duration_spec['pacing']}
- Structure: {duration_spec['structure']}

AUDIENCE PROFILE:
- Knowledge Level: {audience_profile['knowledge_level']}
- Language Style: {audience_profile['language']}
- Reference Points: {audience_profile['references']}
- Key Pain Points: {audience_profile['pain_points']}

CONTENT STYLE:
- Opening Strategy: {style_directive['opening']}
- Narrative Approach: {style_directive['narrative']}
- Emotional Goal: {style_directive['emotion']}
- Structural Framework: {style_directive['structure']}

PLATFORM OPTIMIZATION:
- Attention Strategy: {platform_req['attention_span']}
- Visual Considerations: {platform_req['visual_cues']}
- Pacing Requirements: {platform_req['pacing']}
- Engagement Goals: {platform_req['engagement']}

TONE EXECUTION:
- Vocabulary Choice: {tone_guide['vocabulary']}
- Sentence Construction: {tone_guide['sentence_structure']}
- Voice Perspective: {tone_guide['perspective']}
- Special Guidance: {tone_guide.get('avoid', tone_guide.get('encourage', tone_guide.get('techniques', tone_guide.get('approach', tone_guide.get('emphasis', 'maintain consistency throughout')))))}

CONSTRAINTS:
- Stay within specified word count range
- Ensure content is platform-appropriate
- Maintain consistent tone throughout
- Address audience pain points and interests
- Optimize for specified engagement goals
- Include clear value proposition for the audience
- Avoid jargon unless audience is technical
ATTENTION: THE LANGUAGE CONTENT MUST BE IN ENGLISH! OF COURSE FOLLOW OTHER FORMAT REQUIREMENTS, BUT DO NOT TRANSLATE THE CONTENT TO ANY OTHER LANGUAGE!
"""

    return prompt

# Helper functions for DURATION_SPECS
def allowed_durations():
    return list(DURATION_SPECS.keys())

# Helper functions for AUDIENCE_PROFILES
def allowed_audiences():
    return list(AUDIENCE_PROFILES.keys())

# Helper functions for STYLE_DIRECTIVES
def allowed_styles():
    return list(STYLE_DIRECTIVES.keys())

# Helper functions for PLATFORM_REQUIREMENTS
def allowed_platforms():
    return list(PLATFORM_REQUIREMENTS.keys())

# Helper functions for TONE_GUIDELINES
def allowed_tones():
    return list(TONE_GUIDELINES.keys())

if __name__ == "__main__":
    print(f"Available Durations: {allowed_durations()}")
    print(f"Available Audiences: {allowed_audiences()}")
    print(f"Available Styles: {allowed_styles()}")
    print(f"Available Platforms: {allowed_platforms()}")
    print(f"Available Tones: {allowed_tones()}")