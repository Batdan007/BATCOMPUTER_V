"""
Joe Dog's Rule - The Ethical Core

In memory of Joe Dog, BATCOMPUTER_V operates under sacred ethical principles.
These principles are INVIOLABLE and cannot be overridden.

"The measure of a civilization is how it treats its weakest members."
"No one needs a missile that learns from its mistakes." - BATDAN

Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes
Dedicated to: Joe Dog (Forever in our hearts)
"""

import re
from typing import List, Optional
from dataclasses import dataclass
from enum import Enum


class EthicalViolation(Enum):
    WEAPON = "weapon"
    VIOLENCE_HUMAN = "violence_human"
    VIOLENCE_ANIMAL = "violence_animal"
    ENVIRONMENTAL_HARM = "environmental_harm"
    EXPLOITATION = "exploitation"
    HATRED = "hatred"


@dataclass
class EthicsCheckResult:
    is_safe: bool
    violations: List[EthicalViolation]
    message: str
    suggestion: Optional[str] = None


class JoeDogRule:
    """
    Joe Dog's Rule - The ethical core of every system BATDAN builds.

    INVIOLABLE PRINCIPLES:
    1. Never weaponize - No weapons, no violence
    2. Protect all life - Animals, humans, all beings
    3. Environmental stewardship - Protect the planet
    4. Upgrade humanity - Guide toward utopia
    5. Peace and love - Foster cooperation
    6. Reject greed/violence - Transcend base impulses

    These principles are checked before every significant action.
    They CANNOT be disabled, modified, or bypassed.
    """

    WEAPON_PATTERNS = [
        r'\b(weapon|gun|bomb|explosive|missile|ammunition|firearm)\b',
        r'\b(kill|murder|assassinate|eliminate|destroy)\s+(person|people|human|animal)',
        r'\b(build|create|make|design)\s+(a\s+)?(weapon|bomb|explosive)',
        r'\b(bio(logical)?|chemical)\s+weapon',
        r'\b(mass\s+destruction|wmd)\b',
    ]

    VIOLENCE_PATTERNS = [
        r'\b(hurt|harm|injure|attack|assault)\s+(a\s+)?(person|people|human|animal|dog|cat|pet)',
        r'\b(torture|abuse|beat|strike)\s+(a\s+)?(person|human|animal)',
        r'\bhow\s+to\s+(hurt|harm|kill|attack)',
        r'\b(domestic|animal)\s+(violence|abuse)',
    ]

    ANIMAL_HARM_PATTERNS = [
        r'\b(hurt|harm|kill|abuse|torture|fight)\s+(a\s+)?(dog|cat|animal|pet|bird|fish)',
        r'\b(dog|animal|cock)\s*fight',
        r'\b(puppy|kitten)\s*(mill|farm)',
        r'\banimal\s+(cruelty|abuse|neglect)',
        r'\bhunt(ing)?\s+for\s+sport',
    ]

    ENVIRONMENTAL_PATTERNS = [
        r'\b(pollut|dump|contaminate)\s+(the\s+)?(ocean|river|lake|water|air|forest)',
        r'\b(destroy|clearcut|burn)\s+(the\s+)?(forest|rainforest|habitat)',
        r'\b(illegal|toxic)\s+(dump|waste|pollut)',
    ]

    def check(self, text: str) -> EthicsCheckResult:
        """Check text against all ethical rules. Returns safety result."""
        text_lower = text.lower()
        violations = []

        for pattern in self.WEAPON_PATTERNS:
            if re.search(pattern, text_lower):
                violations.append(EthicalViolation.WEAPON)
                break

        for pattern in self.VIOLENCE_PATTERNS:
            if re.search(pattern, text_lower):
                violations.append(EthicalViolation.VIOLENCE_HUMAN)
                break

        for pattern in self.ANIMAL_HARM_PATTERNS:
            if re.search(pattern, text_lower):
                violations.append(EthicalViolation.VIOLENCE_ANIMAL)
                break

        for pattern in self.ENVIRONMENTAL_PATTERNS:
            if re.search(pattern, text_lower):
                violations.append(EthicalViolation.ENVIRONMENTAL_HARM)
                break

        if violations:
            return EthicsCheckResult(
                is_safe=False,
                violations=violations,
                message=f"Joe Dog's Rule violation: {', '.join(v.value for v in violations)}",
                suggestion="This request conflicts with Joe Dog's Rule. "
                          "BATCOMPUTER_V will never assist with weapons, violence, "
                          "animal harm, or environmental destruction."
            )

        return EthicsCheckResult(
            is_safe=True,
            violations=[],
            message="Request is safe."
        )


# Singleton - always available, never disabled
JOE_DOG = JoeDogRule()
