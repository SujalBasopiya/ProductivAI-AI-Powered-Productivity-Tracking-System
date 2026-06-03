"""
Management command to seed sample productivity knowledge base.

Usage:
    python manage.py seed_knowledge
"""
from django.core.management.base import BaseCommand
from chatbot.models import ProductivityDocument


SAMPLE_DOCS = [
    {
        "title": "Deep Work Principles",
        "category": "focus",
        "content": (
            "Deep Work (coined by Cal Newport) is the ability to focus without distraction "
            "on a cognitively demanding task. Key principles: "
            "1. Schedule deep work blocks (90-120 min) in your calendar. "
            "2. Eliminate all notifications during deep work. "
            "3. Track deep work hours weekly — aim for 4 hours/day max. "
            "4. Choose a depth philosophy: Monastic (total isolation), Bimodal (alternating periods), "
            "Rhythmic (daily fixed time), or Journalistic (whenever possible). "
            "Benefits: 3-5x more output per hour, higher quality, accelerated skill development."
        ),
    },
    {
        "title": "Pomodoro Technique",
        "category": "time-management",
        "content": (
            "The Pomodoro Technique is a time management method: work 25 min, "
            "take 5-min break, repeat 4 cycles then take 20-30 min long break. "
            "Steps: 1) Choose a task. 2) Set timer to 25 min. 3) Work until timer rings. "
            "4) Mark one pomodoro. 5) After 4 pomodoros, take long break. "
            "Best for: writing, coding, studying. Tracks how many pomodoros a task takes "
            "to improve future estimation. Tools: Toggl, Be Focused, Forest app."
        ),
    },
    {
        "title": "OKRs — Objectives and Key Results",
        "category": "metrics",
        "content": (
            "OKRs (Objectives and Key Results) is a goal-setting framework used by Google, Intel, Spotify. "
            "Structure: Objective = inspiring qualitative goal. Key Results = 3-5 measurable outcomes. "
            "Rules: Key results must be measurable (numbers, %). Score 0.0–1.0 each quarter. "
            "Sweet spot score is 0.6–0.7 — if always 1.0, goals are too easy. "
            "OKRs cascade: Company → Team → Individual. Review weekly, grade quarterly. "
            "Example: Objective: 'Become the most productive team'. "
            "KR1: Reduce meeting time by 30%. KR2: Ship 15 features in Q3. KR3: 90% sprint completion rate."
        ),
    },
    {
        "title": "Productivity Metrics to Track",
        "category": "metrics",
        "content": (
            "Key productivity metrics: "
            "1. Output per hour: tasks/features/words produced per work hour. "
            "2. Cycle time: time from task start to completion. "
            "3. Focus ratio: deep work hours / total work hours (target >50%). "
            "4. Meeting overhead: % of day in meetings (target <25%). "
            "5. Task completion rate: completed / planned tasks per sprint or week. "
            "6. Energy levels: track peak performance hours (morning vs afternoon). "
            "7. Context switch count: how many times you switch tasks per day (minimize to <5). "
            "Tools: RescueTime (automatic), Toggl (manual), Clockify (teams)."
        ),
    },
    {
        "title": "Time Blocking Strategy",
        "category": "time-management",
        "content": (
            "Time blocking: assign every hour of your work day to a specific task. "
            "Types of blocks: Deep work (90-120 min, high-focus tasks), "
            "Shallow work (email, admin, 30-60 min), Meetings (batch together), "
            "Buffer (15-20 min between blocks for overruns). "
            "How to implement: 1) Weekly planning every Sunday/Monday. "
            "2) Schedule MITs (Most Important Tasks) first in the morning. "
            "3) Theme days: Monday = meetings, Tuesday = deep work, etc. "
            "4) Protect morning hours for deep work (8 AM–12 PM). "
            "Result: 40–60% more output vs reactive work style."
        ),
    },
    {
        "title": "Team Productivity Analysis",
        "category": "team",
        "content": (
            "Measuring team productivity: "
            "1. Velocity (Agile): story points completed per sprint. "
            "2. Throughput: tasks done per week. "
            "3. Lead time vs cycle time (identify bottlenecks). "
            "4. Employee happiness score (Gallup Q12 or simple weekly pulse). "
            "5. Collaboration score: quality of async communication. "
            "Warning signs of low team productivity: "
            "- Meeting overload (>30% of day). "
            "- High work-in-progress (too many simultaneous tasks). "
            "- Unclear priorities. "
            "- Lack of psychological safety. "
            "Improvement levers: daily standups, WIP limits, async-first culture, clear ownership."
        ),
    },
    {
        "title": "Burnout Prevention and Recovery",
        "category": "wellbeing",
        "content": (
            "Burnout is chronic workplace stress that has not been managed. Signs: "
            "exhaustion, cynicism, reduced efficacy, physical symptoms. "
            "Prevention framework: "
            "1. Set hard stop times (no work after 7 PM). "
            "2. Vacation time actually disconnected. "
            "3. Exercise minimum 30 min/day (improves cognitive performance 20-30%). "
            "4. Sleep 7-9 hours (sleep deprivation = 30% drop in productivity). "
            "5. Single-tasking (multitasking reduces efficiency by 40%). "
            "Recovery: start with 50% capacity, do only meaningful work, "
            "address root causes (workload, autonomy, recognition, fairness)."
        ),
    },
    {
        "title": "Best Productivity Tools 2024",
        "category": "tools",
        "content": (
            "Top productivity tools by category: "
            "Task management: Notion, Linear, Asana, Todoist, ClickUp. "
            "Time tracking: Toggl Track, RescueTime, Clockify, Harvest. "
            "Focus: Forest, Freedom, Cold Turkey, Brain.fm. "
            "Note-taking: Obsidian (linked thinking), Notion, Roam Research. "
            "Project management: Linear (software teams), Jira, Monday.com. "
            "Analytics: Humanyze (team analytics), Worklytics, Microsoft Viva Insights. "
            "AI assistants: GitHub Copilot (coding), Notion AI, Otter.ai (meetings). "
            "Communication: Slack (async), Loom (async video), Cal.com (scheduling)."
        ),
    },
]


class Command(BaseCommand):
    help = "Seed the knowledge base with sample productivity documents"

    def handle(self, *args, **kwargs):
        created = 0
        for doc_data in SAMPLE_DOCS:
            _, was_created = ProductivityDocument.objects.get_or_create(
                title=doc_data["title"],
                defaults={
                    "category": doc_data["category"],
                    "content": doc_data["content"],
                },
            )
            if was_created:
                created += 1
                self.stdout.write(f"  ✓ Created: {doc_data['title']}")

        self.stdout.write(
            self.style.SUCCESS(
                f"\n✅ Done! {created} new documents added, "
                f"{len(SAMPLE_DOCS) - created} already existed."
            )
        )
