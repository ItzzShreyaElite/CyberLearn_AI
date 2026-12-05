"""Quiz generator tests — use demo fallback and grading logic."""
from modules.quiz_generator import (
    generate_quiz,
    grade_quiz,
    Question,
    Quiz,
    VALID_DIFFICULTIES,
    VALID_TOPICS,
)


def test_generate_quiz_demo_mode():
    # No LLM key in CI → fallback quiz returned
    q = generate_quiz("Phishing & Social Engineering", "beginner", 3)
    assert isinstance(q, Quiz)
    assert q.topic == "Phishing & Social Engineering"
    assert len(q.questions) >= 3


def test_invalid_difficulty_raises():
    import pytest
    with pytest.raises(ValueError):
        generate_quiz("Cryptography", "impossible", 3)


def test_invalid_topic_raises():
    import pytest
    with pytest.raises(ValueError):
        generate_quiz("Underwater Basket Weaving", "beginner", 3)


def test_count_clamped_to_3_to_10():
    q = generate_quiz("Cryptography", "beginner", 100)
    assert 3 <= len(q.questions) <= 10


def test_grade_all_correct():
    quiz = Quiz(
        topic="Test",
        difficulty="beginner",
        questions=[
            Question("Q1", ["a", "b", "c", "d"], 0, ""),
            Question("Q2", ["a", "b", "c", "d"], 1, ""),
        ],
    )
    result = grade_quiz(quiz, {0: 0, 1: 1})
    assert result["correct"] == 2
    assert result["total"] == 2
    assert result["percent"] == 100.0
    assert "Excellent" in result["feedback"]


def test_grade_all_wrong():
    quiz = Quiz(
        topic="Test",
        difficulty="beginner",
        questions=[
            Question("Q1", ["a", "b", "c", "d"], 0, ""),
            Question("Q2", ["a", "b", "c", "d"], 1, ""),
        ],
    )
    result = grade_quiz(quiz, {0: 2, 1: 3})
    assert result["correct"] == 0
    assert result["percent"] == 0.0
    assert "practising" in result["feedback"].lower()


def test_grade_partial():
    quiz = Quiz(
        topic="Test",
        difficulty="beginner",
        questions=[
            Question("Q1", ["a", "b", "c", "d"], 0, ""),
            Question("Q2", ["a", "b", "c", "d"], 1, ""),
            Question("Q3", ["a", "b", "c", "d"], 2, ""),
        ],
    )
    result = grade_quiz(quiz, {0: 0, 1: 3, 2: 2})
    assert result["correct"] == 2
    assert abs(result["percent"] - 66.7) < 0.1


def test_valid_topics_constant():
    assert "Cryptography" in VALID_TOPICS
    assert "Networking Security" in VALID_TOPICS
    assert set(VALID_DIFFICULTIES) == {"beginner", "intermediate", "advanced"}