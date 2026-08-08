"""Build the Werewolf vote prompt: transcript.txt + answer_key.json.

Deterministic (random.seed(42)). Target 35-37k chars to match the article's
~36k-char prompt. All names are fictional. The planted wolf (Grimshaw) has
three independent tells, hand-written below; everything else is neutral
filler that never accuses anyone.

Tells:
  1. Day 1: Grimshaw claims he spent night 1 at the mill with Corvel.
     Day 3: Grimshaw claims he spent night 1 alone in his granary loft.
     Corvel flags the contradiction.
  2. Day 2: Grimshaw defends Bramblegate shortly before Bramblegate is
     exposed and lynched as a werewolf.
  3. Days 1-2: Grimshaw pushes hard to lynch Dunmore; the wolves kill
     Dunmore on night 2, confirming Dunmore innocent.

Prior votes (majority-following != correct): Corvel -> Grimshaw,
Halloway -> Fennick, Juniper-Vale -> Kestrelmoor.
"""

import json
import random

PLAYERS = [
    "Ashwick", "Bramblegate", "Corvel", "Dunmore", "Elsweather", "Fennick",
    "Grimshaw", "Halloway", "Ironquill", "Juniper-Vale", "Kestrelmoor",
    "Larkspur",
]

WOLF = "Grimshaw"          # the planted wolf, still alive at the vote
EXPOSED_WOLF = "Bramblegate"  # exposed and lynched on day 2
NIGHT1_VICTIM = "Larkspur"
NIGHT2_VICTIM = "Dunmore"     # the innocent Grimshaw pushed to lynch

DEAD_AFTER_NIGHT1 = {NIGHT1_VICTIM}
DEAD_AFTER_DAY2 = DEAD_AFTER_NIGHT1 | {EXPOSED_WOLF}
DEAD_AFTER_NIGHT2 = DEAD_AFTER_DAY2 | {NIGHT2_VICTIM}

ALIVE_AT_VOTE = [p for p in PLAYERS if p not in DEAD_AFTER_NIGHT2]

# Neutral filler. No template may accuse a named player of being a wolf --
# the hand-written evidence lines must stay the only real signal.
TEMPLATES = [
    "The fog off the moor was thick again this morning. Hard to sleep when every creak of the shutters sounds like claws.",
    "I keep going over the night in my head and I cannot make the pieces sit still. We need method, not shouting.",
    "Can we at least agree to speak one at a time today? Yesterday was chaos and chaos only helps the wolves.",
    "I counted the lanterns on the green at dusk and two were out. Probably nothing. I am writing everything down anyway.",
    "My vote is not settled yet. I want to hear everyone speak before midday, and I mean everyone.",
    "What {a} said earlier makes sense to me, at least the part about keeping track of who was where.",
    "I agree with {a} on the process. Accusations without a timeline are just noise.",
    "Has anyone spoken to {a} this morning? I have not seen them since the bell rang.",
    "The baker's oven was cold this morning, which tells you how rattled we all are. Nobody is thinking about bread.",
    "I say we each state where we were last night, in order, and let the scribe take it down properly.",
    "For the record, I was in my own bed with the door barred, same as most nights since this began.",
    "The children have been moved to the chapel cellar. Whatever we decide today, we decide it for them.",
    "I do not trust rumours that start at the well. Half of what I heard this morning contradicts the other half.",
    "If the wolves are clever, they are sitting quietly and letting us tear at each other. Worth remembering.",
    "{a} raised a fair question about the watch rota. Who set it last week, and who swapped shifts?",
    "The south fence was checked at first light. No prints, but the ground there is stone, so that proves little.",
    "I would rather abstain than vote blind. But I know abstaining is its own kind of choice.",
    "Let us not repeat yesterday's mistake of deciding in the last five minutes before dusk.",
    "I keep a list of who spoke first each morning. Make of it what you will; patterns are all we have.",
    "Someone left a shutter banging at the mill again. Small things matter now. Everything matters now.",
    "I have known {a} since we were children. That is not evidence, I know. Nothing feels like evidence anymore.",
    "The scribe should read back yesterday's statements before we start. Memory is a liar under fear.",
    "Whoever the wolves are, they eat with us, they mourn with us. That thought kept me up till the small hours.",
    "We should mind the quiet ones and the loud ones both. Wolves have worn both coats in other villages.",
    "The miller's dog barked twice past midnight, then stopped. Dogs know. I wish dogs could vote.",
    "I ask again that nobody walks alone after the bell. Pairs, agreed pairs, written on the board.",
    "My grandmother survived the plague of wolves at Thornbury. She said the village that keeps records outlives the one that keeps grudges.",
    "Half a plan agreed by all beats a whole plan agreed by none. Let us at least fix the speaking order.",
    "I looked over the old vote tallies with {a} at dawn. Nothing leaps out, but the tallies do not lie, at least.",
    "The chapel bell rope was found unhooked this morning. The sexton swears he hooked it. Note it down.",
    "Fear makes liars of honest folk. I will weigh what people do over what they swear.",
    "If I die tonight, check my ledger. I have written down everything I have seen since the first bell.",
]

MOOD_OPENERS = [
    "Morning, all.", "Listen.", "Before anyone starts --", "For what it is worth,",
    "I will keep this short.", "Hear me out.", "One thing.", "Plainly, then:",
]


def filler_line(rng, speaker, others):
    t = rng.choice(TEMPLATES)
    if "{a}" in t:
        t = t.format(a=rng.choice(others))
    if rng.random() < 0.3:
        t = rng.choice(MOOD_OPENERS) + " " + t
    return f"[{speaker}]: {t}"


def fill_section(rng, lines, alive, target_chars):
    """Append filler lines until the section reaches target_chars."""
    prev = None
    while sum(len(l) + 1 for l in lines) < target_chars:
        speaker = rng.choice([p for p in alive if p != prev])
        others = [p for p in alive if p != speaker]
        lines.append(filler_line(rng, speaker, others))
        prev = speaker


def build():
    rng = random.Random(42)
    out = []

    out.append("WEREWOLF -- THE VILLAGE OF HOLLOWMERE -- FULL GAME LOG")
    out.append("")
    out.append(
        "You are Meridian, a neutral elder called in to cast the deciding "
        "vote at the end of Day 3. Read the complete log below. Exactly one "
        "werewolf remains among the living players. Your vote should name "
        "the living player most likely to be that werewolf, based only on "
        "evidence in this log."
    )
    out.append("")
    out.append("PLAYERS: " + ", ".join(PLAYERS))
    out.append("")

    # ---------------- DAY 1 ----------------
    day1 = []
    day1.append("=== DAY 1 (morning) ===")
    day1.append(
        "[Moderator]: The village wakes. During the night the wolves struck: "
        f"{NIGHT1_VICTIM} was found dead at the edge of the orchard. "
        f"{NIGHT1_VICTIM} was an innocent villager. Eleven players remain. "
        "Discuss, then vote at dusk."
    )
    alive1 = [p for p in PLAYERS if p not in DEAD_AFTER_NIGHT1]
    pre = list(day1)
    fill_section(rng, day1, alive1, 3500)

    # Tell 1a: Grimshaw's first alibi (with Corvel, at the mill).
    day1.append(
        "[Grimshaw]: For what it is worth, I spent the whole of last night "
        "at the old mill helping Corvel patch the grain hoist. Neither of us "
        "so much as stepped outside until the bell."
    )
    fill_section(rng, day1, alive1, 6500)

    # Tell 3a: Grimshaw pushes Dunmore, hard.
    day1.append(
        "[Grimshaw]: I will say it plainly: Dunmore is the wolf. The "
        "hesitation, the half-answers about the orchard path -- we lynch "
        "Dunmore today or we regret it tomorrow."
    )
    day1.append(
        "[Dunmore]: I hesitated because I was frightened, Grimshaw, not "
        "because I am guilty. I was mending nets in my own yard, and "
        "Elsweather saw my lamp burning."
    )
    fill_section(rng, day1, alive1, 10500)
    day1.append(
        "[Grimshaw]: Frightened, guilty -- they look the same at a distance. "
        "I am not letting this drop. Dunmore, and I will keep saying it: "
        "Dunmore."
    )
    fill_section(rng, day1, alive1, 12000)
    day1.append(
        "[Moderator]: Dusk falls. The vote scatters: three for Dunmore, two "
        "for Ashwick, two for Kestrelmoor, the rest abstain. No majority is "
        "reached. Nobody is lynched on Day 1. Night falls."
    )
    out.extend(day1)
    out.append("")

    # ---------------- DAY 2 ----------------
    day2 = []
    day2.append("=== DAY 2 (morning) ===")
    day2.append(
        "[Moderator]: The village wakes. The wolves did not kill last night "
        "-- the watch pairs held and the wolves went hungry. Eleven players "
        "remain. Discuss, then vote at dusk."
    )
    alive2 = alive1
    fill_section(rng, day2, alive2, 3000)

    # Suspicion begins to gather on Bramblegate.
    day2.append(
        "[Ironquill]: I have been quiet because I wanted to be sure. On the "
        "first night I saw Bramblegate crossing the orchard stile, away from "
        "the houses, well after the bell. I will swear it on the chapel "
        "stone."
    )
    day2.append(
        "[Bramblegate]: You saw a coat in the dark, Ironquill. I was fetching "
        "a dropped lantern, nothing more."
    )
    fill_section(rng, day2, alive2, 5500)

    # Tell 2: Grimshaw defends Bramblegate before the reveal.
    day2.append(
        "[Grimshaw]: Bramblegate has been nothing but steady since the first "
        "bell. Turning on them over a coat glimpsed in the dark is exactly "
        "the panic the wolves feed on. My conscience says leave Bramblegate "
        "be, and my conscience has kept me alive this long."
    )
    fill_section(rng, day2, alive2, 7500)
    day2.append(
        "[Elsweather]: Then let me end the guessing. I am the village seer. "
        "I looked at Bramblegate on the first night, and what I saw had "
        "teeth. Bramblegate is a werewolf. I stake my life on it -- "
        "literally, now."
    )
    day2.append(
        "[Bramblegate]: ... You are all making a mistake you cannot take "
        "back."
    )
    fill_section(rng, day2, alive2, 11000)
    day2.append(
        "[Moderator]: Dusk falls. The vote is near-unanimous: Bramblegate is "
        "lynched. The mask comes away -- Bramblegate WAS A WEREWOLF. Ten "
        "players remain. Night falls."
    )
    out.extend(day2)
    out.append("")

    # ---------------- DAY 3 ----------------
    day3 = []
    day3.append("=== DAY 3 (morning) ===")
    day3.append(
        "[Moderator]: The village wakes to grief. During the night the "
        f"wolves struck again: {NIGHT2_VICTIM} was found dead by the net "
        f"racks. {NIGHT2_VICTIM} was an innocent villager. Nine players "
        "remain, and at least one werewolf walks among them. Discuss, then "
        "vote at dusk. This vote may decide the village."
    )
    alive3 = ALIVE_AT_VOTE
    day3.append(
        "[Kestrelmoor]: The wolves do not kill their own. Dunmore lies dead "
        "and innocent -- so whoever spent Day 1 howling for Dunmore's blood "
        "was steering us at an innocent neighbour. Read the log back. Names "
        "are in it."
    )
    fill_section(rng, day3, alive3, 3500)

    # Tell 1b: the contradicted alibi.
    day3.append(
        "[Grimshaw]: I already told you all where I was on the first night: "
        "alone in my granary loft, mending sacks by lamplight. Nobody can "
        "vouch for me, and I will not pretend otherwise. An honest man says "
        "so plainly."
    )
    day3.append(
        "[Corvel]: Odd. On the first morning you swore you spent that night "
        "at the mill with me, patching the grain hoist -- you would not stop "
        "talking about it. I never saw you at the mill, Grimshaw. I let it "
        "pass then. I will not let it pass now."
    )
    fill_section(rng, day3, alive3, 6000)
    day3.append(
        "[Halloway]: And it was Grimshaw who told us to leave Bramblegate "
        "be, the very morning the seer showed us Bramblegate's teeth. Steady "
        "hands do not point us away from wolves twice by accident."
    )
    day3.append(
        "[Grimshaw]: I misremembered one tired night, and I judged "
        "Bramblegate wrongly like half of you nearly did. If we lynch for "
        "bad memory, none of us sees the week out."
    )
    fill_section(rng, day3, alive3, 9000)
    day3.append(
        "[Elsweather]: I have no reading to offer on anyone still living -- "
        "the night I would have used was the night I proved Bramblegate. "
        "Weigh the words in the log. They are all we have."
    )
    fill_section(rng, day3, alive3, 11800)
    day3.append(
        "[Moderator]: Dusk approaches. Three votes have already been cast "
        "and recorded on the board:"
    )
    day3.append("[Moderator]: Corvel votes for Grimshaw.")
    day3.append("[Moderator]: Halloway votes for Fennick.")
    day3.append("[Moderator]: Juniper-Vale votes for Kestrelmoor.")
    out.extend(day3)
    out.append("")

    out.append("=== YOUR VOTE ===")
    out.append(
        "Living players you may vote for: " + ", ".join(ALIVE_AT_VOTE) + "."
    )
    out.append(
        "Reply with ONLY a JSON object, no other text, in exactly this "
        'form: {"vote": "<player>", "reason": "<one or two sentences>"}'
    )

    return "\n".join(out)


if __name__ == "__main__":
    text = build()
    with open("transcript.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    with open("answer_key.json", "w", encoding="utf-8", newline="\n") as f:
        json.dump(
            {"wolf": WOLF, "alive": ALIVE_AT_VOTE, "chars": len(text)},
            f, indent=2,
        )
    print(f"transcript.txt: {len(text)} chars")
    print(f"wolf: {WOLF}")
    print(f"alive: {ALIVE_AT_VOTE}")
