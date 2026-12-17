import re

TOPICS = "your devices, consumption charts, overconsumption alerts, kWh, how often data arrives, or logging in"

# Ordered: the first matching rule wins, so specific rules come before general ones.
RULES = [
    (r"\b(hi|hello|hey|good (morning|afternoon|evening))\b",
     "Hello! I'm the support assistant. Ask me about " + TOPICS + "."),
    (r"\b(thanks|thank you|thx)\b", "You're welcome! Ask me anything else if you need to."),
    (r"\b(bye|goodbye|see you)\b", "Goodbye! Have a great day."),
    (r"\b(max|maximum)\b.*\b(consumption|limit)\b|\blimit of a device\b",
     "Each device has a maximum hourly consumption (kWh) set by an administrator. "
     "If a device's total for one hour goes above it, you get an alert."),
    (r"overconsum|exceed|too much|alert|warning|notification|limit",
     "When one of your devices uses more energy in an hour than its maximum, a pop-up alert "
     "appears right away while you're logged in."),
    (r"chart|graph|histor|calendar|past consumption|previous days?",
     "Open your dashboard, pick a device and choose a day in the calendar to see its hourly "
     "consumption as a chart."),
    (r"\bkwh\b|kilowatt",
     "kWh (kilowatt-hour) is the energy a device uses: a 1 kW device running for one hour uses 1 kWh."),
    (r"how often|every 10 minutes|interval|measured|simulat|reading",
     "Each smart meter sends a reading every 10 minutes. The system adds them up into hourly totals."),
    (r"\bhourly\b|per hour",
     "Hourly consumption is the sum of the 10-minute readings within one hour, in kWh."),
    (r"my devices?|device list|which devices|add (a )?device|new device|assign",
     "Your devices are listed on your dashboard. Administrators add devices and assign them "
     "to users, so ask your administrator if one is missing."),
    (r"password|log ?in|sign in|forgot|can'?t access|cannot access",
     "Log in with your username and password. If you forgot them or can't get in, ask an administrator."),
    (r"\b(save|saving|reduce|lower|cheaper|tips?)\b",
     "To use less energy: switch off devices you don't use, avoid peak evening hours "
     "and check your charts for unusual spikes."),
    (r"\b(admin|administrator|human|agent|real person|contact|speak to|talk to)\b",
     "Switch the chat to 'Administrator' (buttons at the top) to write to an administrator. They reply while they are online."),
    (r"\bhelp\b|what can you|\bfaq\b",
     "I can answer questions about " + TOPICS + "."),
]

FALLBACK = "Sorry, I don't know that one yet. You can ask me about " + TOPICS + "."


def answer(text: str) -> str | None:
    normalized = text.lower().replace("\u2019", "'")
    for pattern, reply in RULES:
        if re.search(pattern, normalized):
            return reply
    return None  # no rule matched
