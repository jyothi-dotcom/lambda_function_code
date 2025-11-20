import json
import os
from datetime import date, timedelta
from strands.agent import Agent
from prstrands.orchestrator import extract_text_from_response
from prstrands.llm_planner import plan_sprint_ceremonies
from prstrands.payload_builder import build_payload
from prstrands.notifier import send_payloads
# Load configuration from environment or file
def load_config():
    return {
        "team_name": os.getenv("TEAM_NAME", "Phoenix"),
        "channel_name": os.getenv("CHANNEL_NAME", "#sprint-ceremonies"),
        "sprint_length_days": int(os.getenv("SPRINT_LENGTH_DAYS", 14)),
        "sprint_planning_time": os.getenv("SPRINT_PLANNING_TIME", "10:00"),
        "daily_standup_time": os.getenv("DAILY_STANDUP_TIME", "09:00"),
        "technical_refinement_time": os.getenv("TECHNICAL_REFINEMENT_TIME", "14:00"),
        "sprint_review_time": os.getenv("SPRINT_REVIEW_TIME", "14:00"),
        "retrospective_time": os.getenv("RETROSPECTIVE_TIME", "15:15"),
        "webhook_url": os.getenv("WEBHOOK_URL")
    }
def get_next_monday():
    today = date.today()
    days_ahead = (0 - today.weekday() + 7) % 7
    if days_ahead == 0:
        days_ahead = 7
    return today + timedelta(days=days_ahead)
def build_prompt(cfg, sprint_start_date):
    return f"""
    Generate a {cfg['sprint_length_days']}-day sprint schedule for the team "{cfg['team_name']}" starting on {sprint_start_date} (Monday).
    Include:
    - Sprint Planning: First day at {cfg['sprint_planning_time']}, duration 120 min.
    - Daily Standup: Every weekday at {cfg['daily_standup_time']}, duration 15 min.
    - Technical Refinement: Twice mid-sprint at {cfg['technical_refinement_time']}, duration 30 min.
    - Sprint Review: Last day at {cfg['sprint_review_time']}, duration 60 min.
    - Retrospective: Immediately after Review at {cfg['retrospective_time']}, duration 60 min.
    IMPORTANT: Include Daily Standup on first day along with Sprint Planning.
    Output valid JSON list of objects.
    """
def schedule_future_sprints(num_sprints=6):
    cfg = load_config()
    agent = Agent()
    sprint_start = get_next_monday()
    sprint_length = cfg['sprint_length_days']
    for sprint_num in range(1, num_sprints + 1):
        print(f"🚀 Scheduling Sprint {sprint_num} starting {sprint_start}...")
        user_prompt = build_prompt(cfg, sprint_start)
        # Call LLM
        response = agent(user_prompt)
        response_text = extract_text_from_response(response)
        if not isinstance(response_text, str):
            response_text = str(response_text)
        print("🧠 LLM Raw Output (trimmed):")
        print(response_text[:300], "..." if len(response_text) > 300 else "")
        # Parse ceremonies
        ceremonies = plan_sprint_ceremonies(response_text)
        # Build payload
        payload = build_payload(ceremonies)
        # Send to Teams via webhook
        send_payloads(cfg, payload)
        # Compute next sprint start date
        sprint_start += timedelta(days=sprint_length)
# AWS Lambda handler
def lambda_handler(event, context):
    try:
        num_sprints = int(event.get("num_sprints", 6))  # Default: 6 sprints
        schedule_future_sprints(num_sprints)
        return {
            "statusCode": 200,
            "body": json.dumps({"status": "success", "message": f"{num_sprints} sprints scheduled"})
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({"status": "error", "message": str(e)})
        }
 