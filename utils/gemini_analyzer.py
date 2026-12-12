
import json
import re
from google import genai
from google.genai import types


def analyze_research_paper(
    paper_text: str,
    api_key: str,
    model: str = "gemini-3.5-flash-lite"
) -> dict:
    """
    Analyze a research paper using Google Gemini.
    Returns structured research insights.
    """

    if not api_key:
        raise ValueError(
            "Gemini API key is missing. "
            "Please configure your API key."
        )

    if not paper_text or len(paper_text.strip()) < 100:
        raise ValueError(
            "Insufficient research paper text for analysis."
        )

    client = genai.Client(api_key=api_key)

    # Limit input size to avoid excessively large requests.
    # This initial version analyzes the beginning of long papers.
    max_characters = 100000
    text_to_analyze = paper_text[:max_characters]

    prompt = f"""
You are an expert academic research paper analyst.

Analyze the following research paper carefully.

Your task is to identify:

1. Executive Summary
2. Research Objectives
3. Key Findings
4. Research Methodology
5. Experimental Results
6. Research Limitations
7. Research Gaps
8. Future Research Directions
9. Important Keywords
10. Overall Research Contribution

IMPORTANT INSTRUCTIONS:

- Base your analysis only on the supplied research paper.
- Do not invent findings, statistics or experimental results.
- Clearly distinguish explicitly reported information from interpretation.
- If information is unavailable, write "Not explicitly stated".
- Explain technical concepts in understandable language.
- Provide detailed but concise academic analysis.
- Identify limitations and gaps separately.

Return ONLY valid JSON using this exact structure:

{{
    "summary": "Detailed executive summary",
    "objectives": [
        "Research objective 1"
    ],
    "key_findings": [
        "Finding 1"
    ],
    "methodology": {{
        "approach": "Research approach",
        "techniques": [
            "Technique 1"
        ],
        "tools": [
            "Tool 1"
        ]
    }},
    "results": [
        "Experimental result 1"
    ],
    "limitations": [
        "Research limitation 1"
    ],
    "research_gaps": [
        "Research gap 1"
    ],
    "future_directions": [
        "Future research direction 1"
    ],
    "keywords": [
        "Keyword 1"
    ],
    "contribution": "Overall research contribution"
}}

RESEARCH PAPER:

{text_to_analyze}
"""

    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                response_mime_type="application/json"
            )
        )

        if not response.text:
            raise ValueError(
                "Gemini returned an empty response."
            )

        result = json.loads(response.text)

        required_fields = [
            "summary",
            "objectives",
            "key_findings",
            "methodology",
            "results",
            "limitations",
            "research_gaps",
            "future_directions",
            "keywords",
            "contribution"
        ]

        for field in required_fields:
            if field not in result:
                result[field] = (
                    {} if field == "methodology" else []
                    if field != "summary" and field != "contribution"
                    else "Not explicitly stated"
                )

        return result

    except json.JSONDecodeError as error:
        raise ValueError(
            "Gemini returned an invalid JSON response."
        ) from error

    except Exception as error:
        raise RuntimeError(
            f"Gemini analysis failed: {error}"
        ) from error
