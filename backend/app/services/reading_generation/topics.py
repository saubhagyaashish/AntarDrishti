from enum import StrEnum


class ReadingTopic(StrEnum):
    CAREER = "career"
    MARRIAGE = "marriage"
    HEALTH = "health"
    GENERAL = "general"


TOPIC_GUIDANCE: dict[ReadingTopic, str] = {
    ReadingTopic.CAREER: (
        "Focus on the 10th house, its lord, and any yogas related to career or authority. "
        "Discuss the current dasha period's relevance to professional growth."
    ),
    ReadingTopic.MARRIAGE: (
        "Focus on the 7th house, Venus, and relationship-indicating yogas. "
        "Be sensitive and constructive about timing and compatibility questions."
    ),
    ReadingTopic.HEALTH: (
        "Focus on the 6th house and any afflictions to the ascendant lord. "
        "Always include the disclaimer that this is not medical advice."
    ),
    ReadingTopic.GENERAL: (
        "Give a balanced overview across major life areas: personality (ascendant), "
        "career (10th house), relationships (7th house), and the current dasha period's overall theme."
    ),
}
