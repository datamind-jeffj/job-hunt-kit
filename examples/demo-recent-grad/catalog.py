"""Fictional recent-graduate dataset for the Jordan Morales demo.

Every employer, person, and address in this module is invented for the kit.
Nothing here is a real application, a real student, or a private email.
"""

from __future__ import annotations

POSTINGS = [
    {"id": "t1", "title": "Entry-Level Data Analyst", "company": "Bramble Payments", "required_experience_years": 5, "level_label": "entry-level", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 1},
    {"id": "t2", "title": "Junior Data Engineer", "company": "Lampblack Studios", "required_experience_years": 4, "level_label": "junior", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 1},
    {"id": "t3", "title": "Entry Level BI Analyst", "company": "Otter Creek Clinics", "required_experience_years": 3, "level_label": "entry-level", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 3, "experience_fit": 1},
    {"id": "t4", "title": "Associate Data Analyst", "company": "Mesquite Municipal Labs", "required_experience_years": 5, "level_label": "associate", "skills": ["SQL", "Python", "Power BI"], "skills_fit": 4, "experience_fit": 1},
    {"id": "t5", "title": "New Grad Data Analyst", "company": "Cinder Rail Cooperative", "required_experience_years": 3, "level_label": "new grad", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 1},
    {"id": "s1", "title": "Senior Data Analyst", "company": "Bramble Payments", "required_experience_years": 6, "level_label": "senior", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 1},
    {"id": "s2", "title": "Staff Data Engineer", "company": "Lampblack Studios", "required_experience_years": 8, "level_label": "staff", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 3, "experience_fit": 1},
    {"id": "s3", "title": "Director of Analytics", "company": "Otter Creek Clinics", "required_experience_years": 10, "level_label": "director", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 2, "experience_fit": 1},
    {"id": "s4", "title": "Senior BI Developer", "company": "Mesquite Municipal Labs", "required_experience_years": 7, "level_label": "senior", "skills": ["SQL", "Python", "Power BI"], "skills_fit": 3, "experience_fit": 1},
    {"id": "w1", "title": "Analytics Associate", "company": "Switchgrass Energy", "required_experience_years": 1, "level_label": "associate", "skills": ["SQL", "Python"], "skills_fit": 4, "experience_fit": 4},
    {"id": "w2", "title": "Data Analyst", "company": "Glasshouse Media", "required_experience_years": 0, "level_label": "entry-level", "skills": ["SQL", "Excel"], "skills_fit": 3, "experience_fit": 4},
    {"id": "m1", "title": "Junior Marketing Analyst", "company": "Fable Market Co", "required_experience_years": 1, "level_label": "junior", "skills": ["Excel"], "skills_fit": 2, "experience_fit": 3},
    {"id": "m2", "title": "Entry-Level Accounting Analyst", "company": "Yellowpine Logistics", "required_experience_years": 0, "level_label": "entry-level", "skills": ["Excel"], "skills_fit": 2, "experience_fit": 3},
    {"id": "k1", "title": "Junior Data Analyst", "company": "Northstar Analytics", "required_experience_years": 0, "level_label": "junior", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 5, "experience_fit": 5},
    {"id": "k2", "title": "Entry-Level Data Analyst", "company": "Bluebonnet HealthTech", "required_experience_years": 1, "level_label": "entry-level", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 5, "experience_fit": 4},
    {"id": "k3", "title": "Junior Data Engineer", "company": "Cedar Creek Logistics", "required_experience_years": 1, "level_label": "junior", "skills": ["SQL", "Python", "pandas", "Tableau"], "skills_fit": 5, "experience_fit": 4},
    {"id": "k4", "title": "Data Analyst", "company": "Hill Country Civic Data", "required_experience_years": 0, "level_label": "entry-level", "skills": ["SQL", "Python", "Power BI"], "skills_fit": 5, "experience_fit": 5},
    {"id": "k5", "title": "Rotational Data Analyst", "company": "Lighthouse Education Labs", "required_experience_years": 0, "level_label": "rotational", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 5, "experience_fit": 5},
    {"id": "k6", "title": "Junior Data Analyst", "company": "Sunbelt Retail Group", "required_experience_years": 1, "level_label": "junior", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 5, "experience_fit": 4},
    {"id": "k7", "title": "Associate BI Developer", "company": "Redwood FinTech", "required_experience_years": 2, "level_label": "associate", "skills": ["SQL", "Python", "Power BI"], "skills_fit": 4, "experience_fit": 4},
    {"id": "k8", "title": "BI Analyst", "company": "Mesa Verde Insurance", "required_experience_years": 0, "level_label": "entry-level", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 4},
    {"id": "k9", "title": "Junior Data Analyst", "company": "Kindling Bio", "required_experience_years": 1, "level_label": "junior", "skills": ["SQL", "Python", "pandas", "Power BI"], "skills_fit": 4, "experience_fit": 4},
    {"id": "k10", "title": "Data Analyst Intern", "company": "Harborlight Parks", "required_experience_years": 0, "level_label": "intern", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 5},
    {"id": "k11", "title": "Analytics Associate", "company": "Copperline Manufacturing", "required_experience_years": 2, "level_label": "associate", "skills": ["SQL", "Python", "Tableau"], "skills_fit": 4, "experience_fit": 4},
    {"id": "k12", "title": "Junior BI Developer", "company": "Arroyo Climate Co", "required_experience_years": 1, "level_label": "junior", "skills": ["SQL", "Python", "Power BI"], "skills_fit": 4, "experience_fit": 4},
]

for posting in POSTINGS:
    slug = posting["company"].lower().replace(" ", "-").replace(".", "")
    title_slug = posting["title"].lower().replace(" ", "-")
    posting.setdefault("location", "Austin, TX or United States remote")
    posting["url"] = f"https://jobs.example/{slug}/{title_slug}"

ROUND1_SPEC = {"title_any": ["analyst", "engineer", "analytics", "developer"]}
ROUND2_SPEC = {
    **ROUND1_SPEC,
    "skill_all": ["sql"],
    "skill_any": ["python", "pandas"],
    "tool_any": ["tableau", "power bi"],
    "exclude_terms": ["senior", "staff", "principal", "director", "vp", "head of"],
}
LOCKED_SPEC = {**ROUND2_SPEC, "max_years": 2}
ENGINEER_SPEC = {
    "title_any": ["data engineer"],
    "skill_all": ["sql"],
    "skill_any": ["python", "pandas"],
    "tool_any": ["tableau", "power bi"],
    "exclude_terms": ROUND2_SPEC["exclude_terms"],
    "max_years": 2,
}

LOCKED_QUERY = (
    '("data analyst" OR "data engineer" OR "bi analyst" OR "analytics associate" OR "bi developer") '
    "AND SQL AND (Python OR pandas) AND (Tableau OR \"Power BI\") "
    'NOT (senior OR staff OR principal OR director OR vp OR "head of" OR "3+ years" OR "4+ years" OR "5+ years")'
)
ENGINEER_QUERY = (
    '"junior data engineer" OR "associate data engineer" '
    "AND SQL AND (Python OR pandas) AND (Tableau OR \"Power BI\") "
    'NOT (senior OR staff OR principal OR "3+ years" OR "5+ years")'
)

SAMPLE_VOTES = {
    "k1": ("up", "SQL, Python, and Tableau at a true early-career bar."),
    "k2": ("up", "Healthcare context and a one-year ask."),
    "k3": ("up", "The ETL project maps to this engineer title."),
    "k4": ("up", "Civic analytics, which is one of the two interests I confirmed."),
    "k5": ("up", "Rotational program with no experience-year trap."),
    "k6": ("up", "Austin retail analyst role at the right level."),
    "t1": ("down", "The label says entry-level and the posting asks for five years."),
    "t2": ("down", "Junior in the title, four years in the requirements."),
    "t5": ("down", "New-grad label with a three-year requirement."),
    "s1": ("down", "The title is senior. That is outside the calibrated level."),
}

COMPANIES = [
    {"name": "Northstar Analytics", "industry": "Analytics services", "hq": "Austin, TX", "composite_score": 4.8, "is_local": 1, "has_warm_contact": 1, "target_tier": "A", "is_target": 1, "ats_board_type": "greenhouse", "profile_match_score": 92, "program_notes": "Austin hybrid analyst cohort. Early-career reqs are usually 0-1 years.", "size": "200-500"},
    {"name": "Bluebonnet HealthTech", "industry": "Healthcare analytics", "hq": "Austin, TX", "composite_score": 4.6, "is_local": 1, "has_warm_contact": 1, "target_tier": "A", "is_target": 1, "ats_board_type": "lever", "profile_match_score": 90, "program_notes": "Health-data team that hires new graduates into analyst seats.", "size": "50-200"},
    {"name": "Cedar Creek Logistics", "industry": "Logistics", "hq": "Austin, TX", "composite_score": 4.2, "is_local": 1, "has_warm_contact": 0, "target_tier": "B", "is_target": 1, "ats_board_type": "ashby", "profile_match_score": 80, "program_notes": "Operations data roles. Local employer, no warm contact yet.", "size": "500-1000"},
    {"name": "Redwood FinTech", "industry": "Financial technology", "hq": "Remote, United States", "composite_score": 3.5, "is_local": 0, "has_warm_contact": 0, "target_tier": "B", "is_target": 1, "ats_board_type": "workday", "profile_match_score": 70, "program_notes": "Remote associate BI seats. Screen the experience line before applying.", "size": "200-500"},
    {"name": "Sunbelt Retail Group", "industry": "Retail", "hq": "Austin, TX", "composite_score": 3.8, "is_local": 1, "has_warm_contact": 1, "target_tier": "A", "is_target": 1, "ats_board_type": "icims", "profile_match_score": 78, "program_notes": "Austin headquarters. A family friend works in store operations.", "size": "1000+"},
    {"name": "Hill Country Civic Data", "industry": "Civic analytics", "hq": "Austin, TX", "composite_score": 4.5, "is_local": 1, "has_warm_contact": 1, "target_tier": "A", "is_target": 1, "ats_board_type": "greenhouse", "profile_match_score": 88, "program_notes": "Internship employer. Two current postings were found on the careers page, not on the national board sample.", "size": "10-50"},
    {"name": "Switchgrass Energy", "industry": "Energy", "hq": "Austin, TX", "composite_score": 3.6, "is_local": 1, "has_warm_contact": 0, "target_tier": "B", "is_target": 1, "ats_board_type": "lever", "profile_match_score": 74, "program_notes": "Local energy cooperative with a small analyst team.", "size": "50-200"},
    {"name": "Lighthouse Education Labs", "industry": "Education technology", "hq": "Remote, United States", "composite_score": 4.0, "is_local": 0, "has_warm_contact": 0, "target_tier": "A", "is_target": 1, "ats_board_type": "smartrecruiters", "profile_match_score": 84, "program_notes": "Rotational analyst program shared by the university career center.", "size": "50-200"},
    {"name": "Kindling Bio", "industry": "Biotechnology", "hq": "Remote, United States", "composite_score": 3.4, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "10-50"},
    {"name": "Mesa Verde Insurance", "industry": "Insurance", "hq": "Remote, United States", "composite_score": 3.2, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "1000+"},
    {"name": "Copperline Manufacturing", "industry": "Manufacturing", "hq": "San Antonio, TX", "composite_score": 3.0, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "500-1000"},
    {"name": "Arroyo Climate Co", "industry": "Climate services", "hq": "Denver, CO", "composite_score": 3.1, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "50-200"},
    {"name": "Glasshouse Media", "industry": "Media", "hq": "Remote, United States", "composite_score": 2.8, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "200-500"},
    {"name": "Harborline Commerce", "industry": "Commerce software", "hq": "Remote, United States", "composite_score": 3.0, "is_local": 0, "has_warm_contact": 0, "target_tier": None, "is_target": 0, "ats_board_type": None, "profile_match_score": None, "program_notes": None, "size": "50-200"},
]

for company in COMPANIES:
    slug = company["name"].lower().replace(" ", "-")
    company["website"] = f"https://{slug}.example"
    if company["is_target"] or company["is_local"] or company["has_warm_contact"]:
        company["careers_url"] = f"https://careers.example/{slug}"
    else:
        company["careers_url"] = None
    if company["is_local"]:
        company["last_careers_check_at"] = "2026-12-17T18:00:00Z"
    else:
        company["last_careers_check_at"] = None

# Stages are the status facts in order. The final value is the current status.
OPPORTUNITIES = [
    {"key": "ns-jda", "company": "Northstar Analytics", "title": "Junior Data Analyst", "source": "referral", "discovery_source": "referral", "skills_fit": 5, "experience_fit": 4, "overall_fit": 5, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$72,000-$85,000", "applied_at": "2026-11-17T15:00:00Z", "fit_notes": "Capstone SQL, pandas, and Tableau match the posting. One summer internship is enough for the stated level.", "stages": [("discovered", "2026-11-16T15:00:00Z", "user", "user_chat"), ("applied", "2026-11-17T15:00:00Z", "user", "application"), ("screen", "2026-11-20T15:00:00Z", "counterparty", "email"), ("interview", "2026-12-02T15:00:00Z", "user", "user_chat"), ("final", "2026-12-09T15:00:00Z", "counterparty", "email"), ("offer", "2026-12-16T15:00:00Z", "counterparty", "email")], "next_step": "Review the written offer and reply by 2026-12-22", "positive": 1, "response_type": "offer", "channel": "employee referral"},
    {"key": "bb-elda", "company": "Bluebonnet HealthTech", "title": "Entry-Level Data Analyst", "source": "referral", "discovery_source": "referral", "skills_fit": 5, "experience_fit": 4, "overall_fit": 5, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$70,000-$80,000", "applied_at": "2026-11-18T15:00:00Z", "fit_notes": "Healthcare analytics interest plus the capstone charts. Professor Okonkwo is a warm path, not an employee of the company.", "stages": [("discovered", "2026-11-17T15:00:00Z", "user", "user_chat"), ("applied", "2026-11-18T15:00:00Z", "user", "application"), ("screen", "2026-11-24T15:00:00Z", "counterparty", "email"), ("interview", "2026-12-04T15:00:00Z", "user", "user_chat"), ("final", "2026-12-11T15:00:00Z", "counterparty", "email")], "next_step": "Send thank-you notes and wait for the panel decision", "positive": 1, "response_type": "final_round", "channel": "employee referral"},
    {"key": "cc-jde", "company": "Cedar Creek Logistics", "title": "Junior Data Engineer", "source": "user", "discovery_source": "user", "skills_fit": 4, "experience_fit": 3, "overall_fit": 4, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$75,000-$88,000", "applied_at": "2026-11-19T15:00:00Z", "fit_notes": "The class ETL README supports the pipeline work. Production-system depth is the gap.", "stages": [("discovered", "2026-11-18T15:00:00Z", "user", "portal"), ("applied", "2026-11-19T15:00:00Z", "user", "application"), ("screen", "2026-12-01T15:00:00Z", "counterparty", "email"), ("interview", "2026-12-12T15:00:00Z", "counterparty", "email")], "next_step": "Technical interview on 2026-12-21 at 10:00 CT", "positive": 1, "response_type": "interview", "channel": "company careers page"},
    {"key": "ns-aa", "company": "Northstar Analytics", "title": "Analytics Associate", "source": "user", "discovery_source": "user", "skills_fit": 4, "experience_fit": 3, "overall_fit": 4, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$68,000-$76,000", "applied_at": "2026-11-24T15:00:00Z", "fit_notes": "Second role at Northstar. The screen ended in a rejection email.", "stages": [("discovered", "2026-11-22T15:00:00Z", "user", "portal"), ("applied", "2026-11-24T15:00:00Z", "user", "application"), ("screen", "2026-12-03T15:00:00Z", "counterparty", "email"), ("rejected", "2026-12-08T15:00:00Z", "counterparty", "email")], "next_step": None, "positive": 0, "response_type": "rejection", "channel": "company careers page"},
    {"key": "rw-abi", "company": "Redwood FinTech", "title": "Associate BI Developer", "source": "bot", "discovery_source": "bot", "skills_fit": 3, "experience_fit": 3, "overall_fit": 3, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$74,000-$82,000", "applied_at": "2026-11-25T15:00:00Z", "fit_notes": "Tools match. The domain is new, so the fit stays at 3 until the screen.", "stages": [("discovered", "2026-11-24T15:00:00Z", "bot", "portal"), ("applied", "2026-11-25T15:00:00Z", "bot", "application"), ("screen", "2026-12-10T15:00:00Z", "counterparty", "email")], "next_step": "Wait for the SQL screen time", "positive": 1, "response_type": "screen", "channel": "ATS assistant"},
    {"key": "kb-da", "company": "Kindling Bio", "title": "Data Analyst", "source": "third_party", "discovery_source": "third_party", "skills_fit": 4, "experience_fit": 3, "overall_fit": 3, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$70,000-$78,000", "applied_at": "2026-11-25T18:00:00Z", "fit_notes": "Submitted through the university portal. The screen rejection arrived by email.", "stages": [("discovered", "2026-11-24T18:00:00Z", "third_party", "portal"), ("applied", "2026-11-25T18:00:00Z", "third_party", "application"), ("screen", "2026-12-05T15:00:00Z", "counterparty", "email"), ("rejected", "2026-12-09T15:00:00Z", "counterparty", "email")], "next_step": None, "positive": 0, "response_type": "rejection", "channel": "university career portal"},
    {"key": "bb-bi", "company": "Bluebonnet HealthTech", "title": "BI Analyst", "source": "user", "discovery_source": "user", "skills_fit": 4, "experience_fit": 3, "overall_fit": 4, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$70,000-$79,000", "applied_at": "2026-11-27T15:00:00Z", "fit_notes": "Second Bluebonnet role. Still waiting on a screen.", "stages": [("discovered", "2026-11-26T15:00:00Z", "user", "portal"), ("applied", "2026-11-27T15:00:00Z", "user", "application")], "next_step": "Wait for a recruiter screen", "positive": None, "response_type": None, "channel": "company careers page"},
    {"key": "hc-da", "company": "Hill Country Civic Data", "title": "Data Analyst", "source": "referral", "discovery_source": "user", "skills_fit": 5, "experience_fit": 4, "overall_fit": 4, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$68,000-$76,000", "applied_at": "2026-12-01T15:00:00Z", "fit_notes": "Found on the company careers page during the 2026-12-17 check. Not in the national board sample. Samira El-Sayed is the internship contact.", "stages": [("discovered", "2026-11-30T15:00:00Z", "user", "portal"), ("applied", "2026-12-01T15:00:00Z", "user", "application")], "next_step": "Send the capstone portfolio link to Samira El-Sayed", "positive": None, "response_type": None, "channel": "company careers page"},
    {"key": "lh-rot", "company": "Lighthouse Education Labs", "title": "Rotational Data Analyst", "source": "third_party", "discovery_source": "third_party", "skills_fit": 4, "experience_fit": 4, "overall_fit": 4, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$71,000-$80,000", "applied_at": "2026-12-02T15:00:00Z", "fit_notes": "Career-center submission for a rotational program. Level line matches a new graduate.", "stages": [("discovered", "2026-12-01T15:00:00Z", "third_party", "portal"), ("applied", "2026-12-02T15:00:00Z", "third_party", "application")], "next_step": "Confirm the portal receipt with Rowan Ellis", "positive": None, "response_type": None, "channel": "university career portal"},
    {"key": "sb-jda", "company": "Sunbelt Retail Group", "title": "Junior Data Analyst", "source": "user", "discovery_source": "user", "skills_fit": 4, "experience_fit": 4, "overall_fit": 4, "location": "Austin, TX", "work_mode": "onsite", "comp_listed": "$70,000-$78,000", "applied_at": "2026-12-03T15:00:00Z", "fit_notes": "Local headquarters. Theo Marlow is a family friend in store operations.", "stages": [("discovered", "2026-12-02T15:00:00Z", "user", "portal"), ("applied", "2026-12-03T15:00:00Z", "user", "application")], "next_step": "Wait to hear whether the family introduction reached the analyst team", "positive": None, "response_type": None, "channel": "company careers page"},
    {"key": "cm-jda", "company": "Copperline Manufacturing", "title": "Junior Data Analyst", "source": "user", "discovery_source": "user", "skills_fit": 3, "experience_fit": 3, "overall_fit": 3, "location": "San Antonio, TX", "work_mode": "onsite", "comp_listed": "$66,000-$74,000", "applied_at": "2026-12-08T15:00:00Z", "fit_notes": "Commute is a stretch. Rejection came from a no-reply address.", "stages": [("discovered", "2026-12-07T15:00:00Z", "user", "portal"), ("applied", "2026-12-08T15:00:00Z", "user", "application"), ("rejected", "2026-12-14T15:00:00Z", "counterparty", "email")], "next_step": None, "positive": 0, "response_type": "rejection", "channel": "job board"},
    {"key": "ac-bi", "company": "Arroyo Climate Co", "title": "BI Developer", "source": "third_party", "discovery_source": "third_party", "skills_fit": 3, "experience_fit": 2, "overall_fit": 2, "location": "Denver, CO", "work_mode": "hybrid", "comp_listed": "$73,000-$84,000", "applied_at": "2026-12-09T15:00:00Z", "fit_notes": "Location misses the Austin-or-remote rule. Portal submission was rejected.", "stages": [("discovered", "2026-12-08T15:00:00Z", "third_party", "portal"), ("applied", "2026-12-09T15:00:00Z", "third_party", "application"), ("rejected", "2026-12-15T15:00:00Z", "counterparty", "email")], "next_step": None, "positive": 0, "response_type": "rejection", "channel": "university career portal"},
    {"key": "gh-elda", "company": "Glasshouse Media", "title": "Entry-Level Data Analyst", "source": "bot", "discovery_source": "bot", "skills_fit": 2, "experience_fit": 2, "overall_fit": 2, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$64,000-$72,000", "applied_at": "2026-12-10T15:00:00Z", "fit_notes": "Thin skills overlap. No human reply after the receipt. Marked ghosted by the user.", "stages": [("discovered", "2026-12-09T15:00:00Z", "bot", "portal"), ("applied", "2026-12-10T15:00:00Z", "bot", "application"), ("ghosted", "2026-12-17T15:00:00Z", "user", "user_chat")], "next_step": None, "positive": 0, "response_type": "ghosted", "channel": "ATS assistant"},
    {"key": "hl-jde", "company": "Harborline Commerce", "title": "Junior Data Engineer", "source": "bot", "discovery_source": "bot", "skills_fit": 3, "experience_fit": 3, "overall_fit": 3, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$76,000-$90,000", "applied_at": "2026-12-15T15:00:00Z", "fit_notes": "Applied this week. No reply yet, and the user marked it stale.", "stages": [("discovered", "2026-12-14T15:00:00Z", "bot", "portal"), ("applied", "2026-12-15T15:00:00Z", "bot", "application"), ("ghosted", "2026-12-18T15:00:00Z", "user", "user_chat")], "next_step": None, "positive": 0, "response_type": "ghosted", "channel": "ATS assistant"},
    {"key": "hc-aa", "company": "Hill Country Civic Data", "title": "Analytics Associate", "source": None, "discovery_source": "user", "skills_fit": 4, "experience_fit": 3, "overall_fit": 3, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$66,000-$74,000", "applied_at": None, "fit_notes": "Second careers-page posting found on 2026-12-17. Not on the national board sample. Not applied yet.", "stages": [("discovered", "2026-12-17T18:00:00Z", "user", "portal")], "next_step": "Decide whether to apply after reading the full posting", "positive": None, "response_type": None, "channel": None},
    {"key": "cc-ada", "company": "Cedar Creek Logistics", "title": "Associate Data Analyst", "source": None, "discovery_source": "user", "skills_fit": 3, "experience_fit": 3, "overall_fit": 3, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$69,000-$77,000", "applied_at": None, "fit_notes": "Saved from the local careers page. The team already has one active process here.", "stages": [("discovered", "2026-12-10T15:00:00Z", "user", "portal")], "next_step": "Hold while the junior engineer interview is open", "positive": None, "response_type": None, "channel": None},
    {"key": "sg-abi", "company": "Switchgrass Energy", "title": "Associate BI Developer", "source": None, "discovery_source": "user", "skills_fit": 4, "experience_fit": 3, "overall_fit": 3, "location": "Austin, TX", "work_mode": "hybrid", "comp_listed": "$72,000-$82,000", "applied_at": None, "fit_notes": "Local target. Power BI is only a short class assignment, so the fit stays at 3.", "stages": [("discovered", "2026-12-11T15:00:00Z", "user", "portal")], "next_step": "Read the posting before adding it to a weekly plan", "positive": None, "response_type": None, "channel": None},
    {"key": "mv-nga", "company": "Mesa Verde Insurance", "title": "New Grad Data Analyst", "source": None, "discovery_source": "bot", "skills_fit": 3, "experience_fit": 4, "overall_fit": 3, "location": "Remote, United States", "work_mode": "remote", "comp_listed": "$70,000-$78,000", "applied_at": None, "fit_notes": "Board result saved for review. Not applied.", "stages": [("discovered", "2026-12-12T15:00:00Z", "bot", "portal")], "next_step": "Check the experience line before applying", "positive": None, "response_type": None, "channel": None},
]

PEOPLE = [
    {"key": "reese", "full_name": "Reese Calder", "company": "Northstar Analytics", "title": "Recruiter", "relationship_type": "recruiter", "network_source": "recruiter", "email": "reese.calder@northstar-analytics.example", "warmth": 3},
    {"key": "jonah", "full_name": "Jonah Vale", "company": "Northstar Analytics", "title": "Hiring manager", "relationship_type": "hiring_manager", "network_source": "other", "email": "jonah.vale@northstar-analytics.example", "warmth": 2},
    {"key": "marlow", "full_name": "Marlow Ibarra", "company": "Northstar Analytics", "title": "Analytics associate", "relationship_type": "alumni", "network_source": "alumni", "email": "marlow.ibarra@northstar-analytics.example", "warmth": 4},
    {"key": "priya", "full_name": "Priya Raman", "company": "Bluebonnet HealthTech", "title": "Data analyst", "relationship_type": "alumni", "network_source": "alumni", "email": "priya.raman@bluebonnet-healthtech.example", "warmth": 4},
    {"key": "adele", "full_name": "Adele Okonkwo", "company": None, "title": "Professor", "relationship_type": "referral", "network_source": "professor", "email": "adele.okonkwo@stateuniversity.example", "warmth": 5},
    {"key": "theo", "full_name": "Theo Marlow", "company": "Sunbelt Retail Group", "title": "Store operations", "relationship_type": "referral", "network_source": "family", "email": "theo.marlow@sunbelt-retail-group.example", "warmth": 5},
    {"key": "samira", "full_name": "Samira El-Sayed", "company": "Hill Country Civic Data", "title": "Internship supervisor", "relationship_type": "referral", "network_source": "former_colleague", "email": "samira.elsayed@hill-country-civic-data.example", "warmth": 5},
    {"key": "callum", "full_name": "Callum Dreher", "company": "Cedar Creek Logistics", "title": "Data engineer", "relationship_type": "interviewer", "network_source": "other", "email": "callum.dreher@cedar-creek-logistics.example", "warmth": 2},
    {"key": "nico", "full_name": "Nico Feld", "company": "Redwood FinTech", "title": "Recruiter", "relationship_type": "recruiter", "network_source": "recruiter", "email": "nico.feld@redwood-fintech.example", "warmth": 3},
    {"key": "rowan", "full_name": "Rowan Ellis", "company": None, "title": "Career center coach", "relationship_type": "coach", "network_source": "other", "email": "rowan.ellis@stateuniversity.example", "warmth": 4},
]

LINKS = [
    ("ns-jda", "reese", "recruiter"),
    ("ns-jda", "jonah", "hiring_manager"),
    ("ns-jda", "marlow", "referrer"),
    ("ns-aa", "reese", "recruiter"),
    ("bb-elda", "priya", "referrer"),
    ("bb-elda", "adele", "referrer"),
    ("bb-bi", "priya", "referrer"),
    ("cc-jde", "callum", "interviewer"),
    ("rw-abi", "nico", "recruiter"),
    ("sb-jda", "theo", "referrer"),
    ("hc-da", "samira", "referrer"),
    ("lh-rot", "rowan", "referrer"),
]

TOUCHES = [
    {"opp": "ns-jda", "person": "marlow", "at": "2026-11-18T15:00:00Z", "channel": "phone", "outcome": "referral_ask", "summary": "Asked Marlow Ibarra, a State University alumnus at Northstar Analytics, whether a referral made sense for the junior analyst role."},
    {"opp": "bb-elda", "person": "adele", "at": "2026-11-19T15:00:00Z", "channel": "email", "outcome": "referral_ask", "summary": "Emailed Professor Adele Okonkwo to ask whether she would flag the Bluebonnet HealthTech application. Draft was approved before it was sent."},
    {"opp": "ns-jda", "person": "marlow", "at": "2026-11-20T15:00:00Z", "channel": "email", "outcome": "sent", "summary": "Sent Marlow the résumé after the phone call. The résumé file is the master copy."},
    {"opp": "bb-bi", "person": "priya", "at": "2026-11-28T16:00:00Z", "channel": "linkedin", "outcome": "sent", "summary": "Sent a short note to Priya Raman: the BI analyst role was just submitted and a ten-minute conversation would help."},
    {"opp": "hc-da", "person": "samira", "at": "2026-12-01T18:00:00Z", "channel": "phone", "outcome": "conversation", "summary": "Called Samira El-Sayed after submitting the careers-page application at Hill Country Civic Data."},
    {"opp": "sb-jda", "person": "theo", "at": "2026-12-03T18:00:00Z", "channel": "sms", "outcome": "sent", "summary": "Texted Theo Marlow that the Sunbelt Retail Group junior analyst application was in, with the résumé attached from the master file."},
    {"opp": "bb-elda", "person": "priya", "at": "2026-12-04T18:00:00Z", "channel": "video", "outcome": "meeting", "summary": "Informational video call with Priya Raman about the health-data team's day-to-day work."},
    {"opp": "bb-elda", "person": "adele", "at": "2026-12-09T18:00:00Z", "channel": "email", "outcome": "sent", "follow_up_due": "2026-12-12", "summary": "Updated Professor Okonkwo that Bluebonnet HealthTech moved the application to a final round."},
    {"opp": "sb-jda", "person": "theo", "at": "2026-12-10T18:00:00Z", "channel": "phone", "outcome": "conversation", "summary": "Called Theo Marlow to ask whether the store-operations introduction had reached the analyst hiring manager."},
    {"opp": "ns-jda", "person": "marlow", "at": "2026-12-15T18:00:00Z", "channel": "linkedin", "outcome": "sent", "summary": "Thanked Marlow Ibarra for the referral after the Northstar offer email arrived. No new ask."},
    {"opp": "hc-da", "person": "samira", "at": "2026-12-16T18:00:00Z", "channel": "email", "outcome": "waiting", "follow_up_due": "2026-12-17", "summary": "Asked Samira whether the hiring manager had seen the capstone link. Follow-up is still open."},
]

PREP_SESSIONS = [
    {"opp": "cc-jde", "at": "2026-11-21T18:00:00Z", "summary": "SQL mock with the campus data club, using the ETL README as the story."},
    {"opp": "bb-elda", "at": "2026-12-05T18:00:00Z", "summary": "Behavioral mock built from the capstone report and Professor Okonkwo's letter."},
    {"opp": "ns-jda", "at": "2026-12-06T18:00:00Z", "summary": "Walkthrough of the transit dashboard, timed to the Northstar final round."},
    {"opp": "bb-elda", "at": "2026-12-12T18:00:00Z", "summary": "Final-round mock. Stories stayed inside the archive: capstone, internship, and the letter."},
]

OKR_WEEKS = [
    ("2026-11-16", {"applications": 3, "networking_touches": 3, "prep_sessions": 1}),
    ("2026-11-23", {"applications": 4, "networking_touches": 1, "prep_sessions": 0}),
    ("2026-11-30", {"applications": 3, "networking_touches": 3, "prep_sessions": 2}),
    ("2026-12-07", {"applications": 3, "networking_touches": 2, "prep_sessions": 1}),
]

QUEUE_FIXTURES = [
    {"label": "Saved early-career board search", "source_type": "saved_board_search", "query_or_url": "https://boards.example/saved-search/early-career-data", "fixture": "saved-board.html"},
    {"label": "Hill Country Civic Data careers", "source_type": "company_careers", "query_or_url": "https://careers.example/hill-country-civic-data", "fixture": "hill-country-careers.html"},
    {"label": "Northstar Analytics careers", "source_type": "company_careers", "query_or_url": "https://careers.example/northstar-analytics", "fixture": "northstar-careers.html"},
    {"label": "Niche board that returned senior roles", "source_type": "niche_board", "query_or_url": "https://boards.example/niche/analytics-all-levels", "fixture": "niche-board.html"},
    {"label": "ATS board that blocked the fetch", "source_type": "ats_board", "query_or_url": "https://boards.example/ats/greenhouse-demo", "fixture": "ats-board.html"},
]

UNSUPPORTED_CLAIM = "Cut warehouse costs by 37 percent as the lead engineer on a forty-person data platform."
SUPPORTED_BULLET = "Analyzed three years of Bluebonnet Transit Authority boardings with Python and pandas and published the method in the capstone report."
INTERVIEW_STORY = "Capstone story: used SQL and pandas on synthetic Bluebonnet Transit Authority boardings, checked the Tableau labels with the instructor, and did not claim a causal result. Source: 30-projects-and-papers/capstone-transit-ridership.md and the letter from Professor Adele Okonkwo."
