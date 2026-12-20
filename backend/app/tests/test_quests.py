"""
Tests for the quest feature: create, read, list with filters, update,
status changes (state machine), step toggling, delete, and the skill
delete protection (RESTRICT).

Assumes conftest.py provides a `client` fixture: a FastAPI TestClient
connected to a TEST database (never your dev database).
If your fixture has another name, rename `client` below.

Every test creates its own skills and quests with unique names, so the
tests don't depend on each other or on existing data.
"""
import uuid

import pytest

FAKE_ID = "00000000-0000-0000-0000-000000000000"


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def unique(name: str) -> str:
    """Add a random suffix so names never collide between tests."""
    return f"{name}-{uuid.uuid4().hex[:8]}"


def create_skill(client, name: str | None = None, category: str = "backend") -> str:
    response = client.post("/skills", json={
        "name": name or unique("Skill"),
        "category": category,
        "description": "Skill created by the quest tests.",
    })
    assert response.status_code == 201, response.text
    return response.json()["id_skill"]


def quest_payload(skill_ids: list[str], **overrides) -> dict:
    payload = {
        "title": unique("Quest"),
        "topic": "Testing",
        "rank": "C",
        "problem": "A problem to solve.",
        "xp_reward": 50,
        "skill_ids": skill_ids,
        "steps": [
            {"description": "First step"},
            {"description": "Second step"},
        ],
    }
    payload.update(overrides)
    return payload


def create_quest(client, skill_ids: list[str], **overrides) -> dict:
    response = client.post("/quests", json=quest_payload(skill_ids, **overrides))
    assert response.status_code == 201, response.text
    return response.json()


def quest_url(quest: dict) -> str:
    return f"/quests/{quest['id_quest']}"


def step_url(quest: dict, index: int = 0) -> str:
    return f"/quests/{quest['id_quest']}/steps/{quest['steps'][index]['id_step']}"


def start(client, quest: dict):
    return client.post(f"{quest_url(quest)}/start")


def clear(client, quest: dict):
    return client.post(f"{quest_url(quest)}/clear")


def ids(response) -> list[str]:
    return [q["id_quest"] for q in response.json()]


# --------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------

@pytest.fixture
def skill_id(client) -> str:
    return create_skill(client)


@pytest.fixture
def other_skill_id(client) -> str:
    return create_skill(client)


@pytest.fixture
def quest(client, skill_id) -> dict:
    """A quest in status 'available'."""
    return create_quest(client, [skill_id])


@pytest.fixture
def in_progress_quest(client, skill_id) -> dict:
    q = create_quest(client, [skill_id])
    assert start(client, q).status_code == 200
    return q


@pytest.fixture
def cleared_quest(client, skill_id) -> dict:
    q = create_quest(client, [skill_id])
    assert start(client, q).status_code == 200
    assert clear(client, q).status_code == 200
    return q


# --------------------------------------------------------------------------
# POST /quests
# --------------------------------------------------------------------------

class TestCreateQuest:
    def test_returns_201_with_server_defaults(self, client, skill_id):
        body = create_quest(client, [skill_id])

        assert body["status"] == "available"
        assert body["is_public"] is False
        assert body["started_at"] is None
        assert body["cleared_at"] is None
        assert [s["id_skill"] for s in body["skills"]] == [skill_id]

    def test_steps_are_numbered_in_order(self, client, skill_id):
        body = create_quest(client, [skill_id], steps=[
            {"description": "A"},
            {"description": "B"},
            {"description": "C"},
        ])

        assert [(s["position"], s["description"], s["is_done"]) for s in body["steps"]] == [
            (1, "A", False),
            (2, "B", False),
            (3, "C", False),
        ]

    def test_steps_are_optional(self, client, skill_id):
        payload = quest_payload([skill_id])
        del payload["steps"]

        response = client.post("/quests", json=payload)

        assert response.status_code == 201
        assert response.json()["steps"] == []

    def test_quest_can_train_several_skills(self, client, skill_id, other_skill_id):
        body = create_quest(client, [skill_id, other_skill_id])

        assert {s["id_skill"] for s in body["skills"]} == {skill_id, other_skill_id}

    def test_unknown_skill_is_rejected(self, client, skill_id):
        response = client.post("/quests", json=quest_payload([skill_id, FAKE_ID]))

        assert response.status_code == 409
        assert FAKE_ID in response.json()["detail"]

    @pytest.mark.parametrize("override", [
        {"skill_ids": []},            # 1,n rule: at least one skill
        {"rank": "Z"},                # not a Rank
        {"xp_reward": 0},             # gt=0
        {"title": ""},                # min_length=1
    ])
    def test_invalid_input_returns_422(self, client, skill_id, override):
        payload = quest_payload([skill_id])
        payload.update(override)

        response = client.post("/quests", json=payload)

        assert response.status_code == 422

    def test_duplicate_skill_ids_return_422(self, client, skill_id):
        response = client.post("/quests", json=quest_payload([skill_id, skill_id]))

        assert response.status_code == 422

    def test_missing_problem_returns_422(self, client, skill_id):
        payload = quest_payload([skill_id])
        del payload["problem"]

        response = client.post("/quests", json=payload)

        assert response.status_code == 422


# --------------------------------------------------------------------------
# GET /quests/{quest_id}
# --------------------------------------------------------------------------

class TestGetQuest:
    def test_returns_full_quest(self, client, quest):
        response = client.get(quest_url(quest))

        assert response.status_code == 200
        body = response.json()
        assert body["title"] == quest["title"]
        assert body["problem"] == quest["problem"]
        assert len(body["steps"]) == 2

    def test_unknown_quest_returns_404(self, client):
        assert client.get(f"/quests/{FAKE_ID}").status_code == 404


# --------------------------------------------------------------------------
# GET /quests (list + filters)
# --------------------------------------------------------------------------

class TestListQuests:
    def test_returns_summaries_with_skill_names(self, client):
        name = unique("PostgreSQL")
        sid = create_skill(client, name=name)
        q = create_quest(client, [sid])

        response = client.get("/quests")

        assert response.status_code == 200
        summary = next(item for item in response.json() if item["id_quest"] == q["id_quest"])
        assert summary["skills"] == [name]
        assert "problem" not in summary      # a summary, not the full quest
        assert "steps" not in summary

    def test_filter_by_status(self, client, quest, in_progress_quest):
        response = client.get("/quests", params={"status": "in_progress"})

        assert in_progress_quest["id_quest"] in ids(response)
        assert quest["id_quest"] not in ids(response)

    def test_filter_by_rank(self, client, skill_id):
        rank_c = create_quest(client, [skill_id], rank="C")
        rank_a = create_quest(client, [skill_id], rank="A")

        response = client.get("/quests", params={"rank": "A"})

        assert rank_a["id_quest"] in ids(response)
        assert rank_c["id_quest"] not in ids(response)

    def test_filter_by_skill(self, client, skill_id, other_skill_id):
        with_skill = create_quest(client, [skill_id, other_skill_id])
        without_skill = create_quest(client, [other_skill_id])

        response = client.get("/quests", params={"skill_id": skill_id})

        assert with_skill["id_quest"] in ids(response)
        assert without_skill["id_quest"] not in ids(response)
        # a quest with several skills must appear only once
        assert ids(response).count(with_skill["id_quest"]) == 1

    def test_filter_by_topic_is_partial_and_case_insensitive(self, client, skill_id):
        word = unique("Alembic")
        match = create_quest(client, [skill_id], topic=f"Make {word} migrations reversible")
        other = create_quest(client, [skill_id], topic="Something else")

        response = client.get("/quests", params={"topic": word.lower()})

        assert ids(response) == [match["id_quest"]]
        assert other["id_quest"] not in ids(response)

    def test_filters_combine_with_and(self, client, skill_id):
        word = unique("combo")
        target = create_quest(client, [skill_id], topic=word, rank="B")
        wrong_rank = create_quest(client, [skill_id], topic=word, rank="E")

        response = client.get("/quests", params={"topic": word, "rank": "B"})

        assert ids(response) == [target["id_quest"]]
        assert wrong_rank["id_quest"] not in ids(response)

    def test_no_match_returns_empty_list(self, client):
        response = client.get("/quests", params={"topic": unique("nothing-matches")})

        assert response.status_code == 200
        assert response.json() == []

    @pytest.mark.parametrize("params", [{"rank": "Z"}, {"status": "done"}])
    def test_invalid_filter_value_returns_422(self, client, params):
        assert client.get("/quests", params=params).status_code == 422


# --------------------------------------------------------------------------
# PATCH /quests/{quest_id}
# --------------------------------------------------------------------------

class TestUpdateQuest:
    def test_partial_update_changes_only_sent_fields(self, client, quest):
        response = client.patch(quest_url(quest), json={"title": "New title"})

        assert response.status_code == 200
        body = response.json()
        assert body["title"] == "New title"
        assert body["topic"] == quest["topic"]
        assert body["rank"] == quest["rank"]
        assert body["skills"] == quest["skills"]
        assert len(body["steps"]) == 2
        # really saved, not only returned
        assert client.get(quest_url(quest)).json()["title"] == "New title"

    def test_several_fields_at_once(self, client, quest):
        response = client.patch(quest_url(quest), json={"rank": "B", "xp_reward": 120})

        assert response.status_code == 200
        assert response.json()["rank"] == "B"
        assert response.json()["xp_reward"] == 120

    def test_empty_body_changes_nothing(self, client, quest):
        response = client.patch(quest_url(quest), json={})

        assert response.status_code == 200
        assert response.json()["title"] == quest["title"]

    def test_replace_skills(self, client, quest, other_skill_id):
        response = client.patch(quest_url(quest), json={"skill_ids": [other_skill_id]})

        assert response.status_code == 200
        assert [s["id_skill"] for s in response.json()["skills"]] == [other_skill_id]

    def test_unknown_skill_leaves_quest_unchanged(self, client, quest):
        response = client.patch(quest_url(quest), json={"skill_ids": [FAKE_ID]})

        assert response.status_code == 409
        assert client.get(quest_url(quest)).json()["skills"] == quest["skills"]

    @pytest.mark.parametrize("skill_ids", [None, []])
    def test_null_or_empty_skill_ids_return_422(self, client, quest, skill_ids):
        response = client.patch(quest_url(quest), json={"skill_ids": skill_ids})

        assert response.status_code == 422

    def test_replace_steps_while_available(self, client, quest):
        response = client.patch(quest_url(quest), json={"steps": [
            {"description": "New 1"},
            {"description": "New 2"},
            {"description": "New 3"},
        ]})

        assert response.status_code == 200
        assert [(s["position"], s["description"]) for s in response.json()["steps"]] == [
            (1, "New 1"),
            (2, "New 2"),
            (3, "New 3"),
        ]

    def test_simple_fields_editable_while_in_progress(self, client, in_progress_quest):
        response = client.patch(quest_url(in_progress_quest), json={"title": "Still editable"})

        assert response.status_code == 200

    def test_steps_cannot_be_replaced_while_in_progress(self, client, in_progress_quest):
        response = client.patch(quest_url(in_progress_quest), json={"steps": [{"description": "x"}]})

        assert response.status_code == 409

    def test_cleared_quest_cannot_be_edited(self, client, cleared_quest):
        response = client.patch(quest_url(cleared_quest), json={"title": "Rewrite history"})

        assert response.status_code == 409
        assert client.get(quest_url(cleared_quest)).json()["title"] == cleared_quest["title"]

    def test_rejected_update_saves_nothing(self, client, in_progress_quest):
        """The title is set in Python before the 409, but nothing is committed."""
        response = client.patch(quest_url(in_progress_quest), json={
            "title": "Should not be saved",
            "steps": [{"description": "x"}],
        })

        assert response.status_code == 409
        assert client.get(quest_url(in_progress_quest)).json()["title"] == in_progress_quest["title"]

    def test_status_cannot_be_changed_through_patch(self, client, quest):
        """422 if QuestUpdate forbids extra fields, 200 if it ignores them.
        Either way the status must NOT change."""
        response = client.patch(quest_url(quest), json={"status": "cleared"})

        assert response.status_code in (200, 422)
        assert client.get(quest_url(quest)).json()["status"] == "available"

    def test_unknown_quest_returns_404(self, client):
        response = client.patch(f"/quests/{FAKE_ID}", json={"title": "x"})

        assert response.status_code == 404


# --------------------------------------------------------------------------
# POST /quests/{quest_id}/start and /clear (state machine)
# --------------------------------------------------------------------------

class TestStatusTransitions:
    def test_start_sets_status_and_started_at(self, client, quest):
        response = start(client, quest)

        assert response.status_code == 200
        assert response.json()["status"] == "in_progress"
        assert response.json()["started_at"] is not None
        assert response.json()["cleared_at"] is None

    def test_start_twice_returns_409(self, client, in_progress_quest):
        response = start(client, in_progress_quest)

        assert response.status_code == 409
        assert "in_progress" in response.json()["detail"]

    def test_clear_without_start_returns_409(self, client, quest):
        response = clear(client, quest)

        assert response.status_code == 409
        assert response.json()["detail"] == "Cannot go from 'available' to 'cleared'."
        assert client.get(quest_url(quest)).json()["status"] == "available"

    def test_clear_sets_status_and_cleared_at(self, client, in_progress_quest):
        response = clear(client, in_progress_quest)

        assert response.status_code == 200
        assert response.json()["status"] == "cleared"
        assert response.json()["cleared_at"] is not None
        assert response.json()["started_at"] is not None

    def test_cleared_is_terminal(self, client, cleared_quest):
        assert start(client, cleared_quest).status_code == 409
        assert clear(client, cleared_quest).status_code == 409

    @pytest.mark.parametrize("action", ["start", "clear"])
    def test_unknown_quest_returns_404(self, client, action):
        assert client.post(f"/quests/{FAKE_ID}/{action}").status_code == 404


# --------------------------------------------------------------------------
# PATCH /quests/{quest_id}/steps/{id_step}
# --------------------------------------------------------------------------

class TestToggleStep:
    def test_tick_a_step(self, client, in_progress_quest):
        response = client.patch(step_url(in_progress_quest), json={"is_done": True})

        assert response.status_code == 200
        assert response.json()["is_done"] is True
        steps = client.get(quest_url(in_progress_quest)).json()["steps"]
        assert [s["is_done"] for s in steps] == [True, False]

    def test_is_idempotent(self, client, in_progress_quest):
        client.patch(step_url(in_progress_quest), json={"is_done": True})
        response = client.patch(step_url(in_progress_quest), json={"is_done": True})

        assert response.status_code == 200
        assert response.json()["is_done"] is True

    def test_untick_a_step(self, client, in_progress_quest):
        client.patch(step_url(in_progress_quest), json={"is_done": True})
        response = client.patch(step_url(in_progress_quest), json={"is_done": False})

        assert response.json()["is_done"] is False

    def test_available_quest_returns_409(self, client, quest):
        response = client.patch(step_url(quest), json={"is_done": True})

        assert response.status_code == 409

    def test_cleared_quest_returns_409(self, client, cleared_quest):
        response = client.patch(step_url(cleared_quest), json={"is_done": True})

        assert response.status_code == 409

    def test_unknown_step_returns_404(self, client, in_progress_quest):
        url = f"{quest_url(in_progress_quest)}/steps/{FAKE_ID}"

        assert client.patch(url, json={"is_done": True}).status_code == 404

    def test_step_of_another_quest_returns_404(self, client, in_progress_quest, skill_id):
        other = create_quest(client, [skill_id])
        start(client, other)
        url = f"{quest_url(in_progress_quest)}/steps/{other['steps'][0]['id_step']}"

        assert client.patch(url, json={"is_done": True}).status_code == 404
        # the other quest's step must not have changed
        assert client.get(quest_url(other)).json()["steps"][0]["is_done"] is False

    def test_missing_body_returns_422(self, client, in_progress_quest):
        assert client.patch(step_url(in_progress_quest), json={}).status_code == 422


# --------------------------------------------------------------------------
# DELETE /quests/{quest_id}
# --------------------------------------------------------------------------

class TestDeleteQuest:
    def test_delete_available_quest(self, client, quest):
        response = client.delete(quest_url(quest))

        assert response.status_code == 204
        assert response.content == b""
        assert client.get(quest_url(quest)).status_code == 404

    def test_delete_in_progress_quest(self, client, in_progress_quest):
        assert client.delete(quest_url(in_progress_quest)).status_code == 204

    def test_cleared_quest_cannot_be_deleted(self, client, cleared_quest):
        response = client.delete(quest_url(cleared_quest))

        assert response.status_code == 409
        assert client.get(quest_url(cleared_quest)).status_code == 200

    def test_unknown_quest_returns_404(self, client):
        assert client.delete(f"/quests/{FAKE_ID}").status_code == 404


# --------------------------------------------------------------------------
# DELETE /skills/{id} while quests use the skill (RESTRICT)
# --------------------------------------------------------------------------

class TestSkillDeleteProtection:
    def test_skill_used_by_a_quest_cannot_be_deleted(self, client, quest, skill_id):
        response = client.delete(f"/skills/{skill_id}")

        assert response.status_code == 409
        assert client.get(f"/skills/{skill_id}").status_code == 200

    def test_deleting_the_quest_frees_the_skill(self, client, quest, skill_id):
        assert client.delete(quest_url(quest)).status_code == 204

        assert client.delete(f"/skills/{skill_id}").status_code in (200, 204)