import random

# Performance Indicators grouped by DECA cluster
PI_BANK = {
    "Marketing": [
        ("Explain the concept of target markets", "target,market,audience,segment,demographics,customers"),
        ("Identify ways to promote a product", "promote,campaign,social,advertising,discount,event,awareness"),
        ("Explain the nature of customer relationship management", "loyalty,relationship,crm,retention,feedback,follow-up"),
        ("Explain factors that influence customer/client/business buying behavior", "behavior,motivation,price,trend,convenience,brand"),
        ("Demonstrate connections between company actions and results", "results,sales,growth,roi,metrics,profit,traffic"),
    ],
    "Finance": [
        ("Explain the nature of financial needs", "budget,cash,capital,expenses,funding,costs,savings"),
        ("Explain the concept of risk management", "risk,insurance,backup,loss,protect,mitigate,safety"),
        ("Interpret financial statements", "revenue,profit,loss,margin,balance,expenses,income"),
        ("Explain the role of finance in business", "investment,cash flow,budget,allocation,profitability,growth"),
        ("Describe the concept of return on investment", "roi,return,investment,payback,value,profit,cost"),
    ],
    "Hospitality & Tourism": [
        ("Handle difficult customers", "apologize,listen,resolve,refund,compensation,calm,solution"),
        ("Explain the nature of positive customer relations", "service,welcome,experience,satisfaction,reviews,loyalty"),
        ("Demonstrate a customer-service mindset", "helpful,friendly,attitudes,anticipate,needs,quality"),
        ("Identify factors that affect the hospitality and tourism industry", "season,trends,economy,local,events,travel,competition"),
        ("Explain the use of technology in hospitality", "app,booking,online,mobile,digital,automated,reviews"),
    ],
    "Entrepreneurship": [
        ("Identify opportunities for a new business", "opportunity,gap,demand,niche,solution,idea,problem"),
        ("Explain the concept of competitive advantage", "unique,advantage,differentiate,quality,price,value,better"),
        ("Determine the feasibility of a business idea", "feasible,cost,demand,research,survey,profit,test"),
        ("Explain the nature of a business plan", "plan,goals,strategy,timeline,budget,marketing,operations"),
        ("Describe methods of financing a business", "loan,investor,grant,savings,crowdfunding,equity,budget"),
    ],
}

# Reusable building blocks for generating original scenarios
SCENARIO_PARTS = {
    "Marketing": {
        "businesses": ["an independent sneaker boutique", "a local smoothie bar", "a campus bookstore", "a sustainable activewear brand"],
        "roles": ["Marketing Coordinator", "Social Media Specialist", "Brand Associate"],
        "judges": ["Store Owner", "Marketing Director", "VP of Brand Strategy"],
        "problems": [
            "foot traffic among high school and college students has dropped by 20% over the last quarter",
            "a major competitor just opened nearby offering steep introductory discounts",
            "a new eco-friendly product line has launched, but awareness in the local community is low",
        ],
        "goals": [
            "propose a low-budget promotional campaign to boost engagement and repeat visits",
            "present a 30-day customer acquisition plan with clear metrics for success",
        ],
    },
    "Finance": {
        "businesses": ["a family-owned bakery", "a regional fitness chain", "a mid-sized tech repair shop", "a local food truck collective"],
        "roles": ["Financial Analyst", "Assistant Manager", "Junior Consultant"],
        "judges": ["Chief Financial Officer", "Small Business Owner", "Regional Director"],
        "problems": [
            "operating costs have risen 15% this year while prices have stayed the same",
            "the business wants to open a second location but has limited cash reserves",
            "seasonal slowdowns are creating cash flow gaps during winter months",
        ],
        "goals": [
            "recommend a realistic budget adjustment and risk-management plan",
            "outline how to fund the expansion while protecting short-term profitability",
        ],
    },
    "Hospitality & Tourism": {
        "businesses": ["a boutique downtown hotel", "a local amusement park", "a lakeside resort", "a popular brunch café"],
        "roles": ["Guest Relations Coordinator", "Front Desk Supervisor", "Event Associate"],
        "judges": ["General Manager", "Director of Guest Experience", "Operations Manager"],
        "problems": [
            "online reviews have dipped due to long wait times on busy weekends",
            "a major conference group arrived to find part of their reservation delayed",
            "off-peak weekday bookings are down and staff morale is slipping",
        ],
        "goals": [
            "present a service-recovery and communication plan that keeps guests returning",
            "propose practical ways to improve the guest experience without major renovations",
        ],
    },
    "Entrepreneurship": {
        "businesses": ["a student-run tutoring startup", "a mobile car-detailing service", "a custom phone-case shop", "an after-school esports lounge"],
        "roles": ["Co-Founder", "Startup Advisor", "Business Developer"],
        "judges": ["Angel Investor", "Incubator Mentor", "Local Bank Manager"],
        "problems": [
            "you need to prove the idea is financially viable before securing startup funding",
            "early customers love the product, but scaling to meet demand is straining your budget",
            "two similar apps/services already exist, so you need a stronger unique value proposition",
        ],
        "goals": [
            "pitch a clear competitive advantage and a step-by-step launch plan",
            "explain how you will finance the next phase and measure feasibility",
        ],
    },
}


def generate_scenario(event_type="Marketing", num_pis=4):
    """Generate a new DECA-style roleplay scenario and return a dict ready for SQLite."""
    if event_type not in PI_BANK:
        event_type = random.choice(list(PI_BANK.keys()))

    parts = SCENARIO_PARTS[event_type]
    business = random.choice(parts["businesses"])
    role = random.choice(parts["roles"])
    judge_role = random.choice(parts["judges"])
    problem = random.choice(parts["problems"])
    goal = random.choice(parts["goals"])

    # Pick unique performance indicators for this round
    chosen_pis = random.sample(PI_BANK[event_type], k=min(num_pis, len(PI_BANK[event_type])))
    indicators = [pi[0] for pi in chosen_pis]

    # Combine unique keywords from the chosen PIs for grading
    keyword_set = set()
    for _, kw_csv in chosen_pis:
        for kw in kw_csv.split(","):
            keyword_set.add(kw.strip().lower())

    title = f"{event_type}: {business.title()}"
    prompt = f"You work for {business}, where {problem}. Your task is to {goal}."

    return {
        "title": title,
        "event_type": event_type,
        "role": role,
        "judge_role": judge_role,
        "prompt": prompt,
        "indicators": "|".join(indicators),
        "keywords": ",".join(sorted(keyword_set)),
    }
