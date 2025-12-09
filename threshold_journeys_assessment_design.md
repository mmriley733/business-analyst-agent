# Threshold Journeys Assessment Design
## Complete System Architecture

*Collaborative Design by Agent Team:*
- **UX Ritual Designer** — Flow, pacing, emotional journey
- **Archetype Systems Architect** — Scoring, weighting, accuracy
- **Narrative Voice Engineer** — Language, tone, sacred container
- **Data & Privacy Engineer** — Storage, security, consent
- **Technical Implementation Lead** — Code architecture, edge cases

---

# Executive Summary

The Threshold Journeys assessment is not a quiz—it is an **initiation ritual** disguised as an onboarding flow. Every interaction is designed to:

1. Create a **sacred container** before asking vulnerable questions
2. Use **resonance-based selection** rather than analytical choices
3. Apply **weighted scoring with secondary archetype tracking**
4. Deliver results through a **ceremonial reveal** that honors the gravity of transition
5. Capture data for **adaptive prompt personalization** throughout the journey

---

# Part 1: Assessment Philosophy

## 1.1 Core Principles

| Principle | Implementation |
|-----------|----------------|
| **Felt Sense Over Analysis** | Options are sensations/images, not descriptions |
| **No Wrong Answers** | Every choice reveals truth; language never judges |
| **Spacious Pacing** | Transitions breathe; no rushing through vulnerability |
| **Privacy as Container** | "Only you will see this" reinforced at key moments |
| **Ceremonial Weight** | This is a threshold moment, treated as such |

## 1.2 What We're Measuring

The assessment identifies:

1. **Primary Archetype** — The dominant energy shaping this threshold
2. **Secondary Archetype** — Undercurrent energy (may surface later)
3. **Threshold Intensity** — How deep into the transition the user is
4. **Emotional Texture** — Grief-heavy, rage-forward, liberation-seeking, etc.
5. **Support Orientation** — Solitude vs. community, gentle vs. fierce

---

# Part 2: Assessment UX Flow

## 2.1 Complete Flow Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ASSESSMENT FLOW ARCHITECTURE                          │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  [A] THRESHOLD ENTRY                                                         │
│      ├── Welcome Screen (atmospheric, no action required)                    │
│      ├── "You are standing at a threshold" (fade-in text)                   │
│      └── [Begin] — single tap to enter                                       │
│                                                                              │
│  [B] SACRED CONTAINER CREATION (Pre-Assessment)                              │
│      ├── Permission Screen: "This space is yours alone"                      │
│      ├── Intention Setting: "What brought you here?" (optional free text)   │
│      └── Breathing Moment: 3-second pause with subtle animation             │
│                                                                              │
│  [C] THE TEN QUESTIONS                                                       │
│      ├── Question 1-3: Surface patterns (lighter touch)                      │
│      ├── Question 4-6: Deepening (emotional core)                            │
│      ├── Question 7-9: Truth-telling (most vulnerable)                       │
│      └── Question 10: Future vision (expansive close)                        │
│                                                                              │
│  [D] THRESHOLD PAUSE                                                         │
│      ├── "You've answered from a deeper place..." (closing text)            │
│      ├── Atmospheric hold (5 seconds, soft animation)                        │
│      └── [Meet Your Guide] — initiates reveal                                │
│                                                                              │
│  [E] ARCHETYPE REVEAL CEREMONY                                               │
│      ├── Transition animation (threshold imagery)                            │
│      ├── Goddess artwork fade-in (full screen, 3 seconds)                   │
│      ├── Name reveal: "[ARCHETYPE NAME]"                                     │
│      ├── Threshold statement: "Your Threshold Is..."                         │
│      ├── Core paragraph (archetype's message)                                │
│      └── [Enter Your Journey] — proceeds to app                              │
│                                                                              │
│  [F] CHAPTER NAMING (Optional)                                               │
│      ├── "What will you call this chapter of your life?"                    │
│      ├── Placeholder suggestions by archetype                                │
│      └── Skip option (can name later)                                        │
│                                                                              │
│  [G] HOME SCREEN (First Day)                                                 │
│      └── Archetype-themed, first prompt ready                                │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## 2.2 Screen-by-Screen Design

### Screen A: Threshold Entry

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│                                         │
│           ┌───────────────┐             │
│           │               │             │
│           │   [Doorway    │             │
│           │   Animation]  │             │
│           │               │             │
│           └───────────────┘             │
│                                         │
│                                         │
│     You are standing at a threshold.    │
│                                         │
│     This is the space between           │
│     who you were                        │
│     and who you are becoming.           │
│                                         │
│                                         │
│         ┌─────────────────┐             │
│         │      Begin      │             │
│         └─────────────────┘             │
│                                         │
│                                         │
└─────────────────────────────────────────┘

Animation: Soft light pulses through doorway
Typography: Serif, centered, generous line height
Color: Deep charcoal background, warm ivory text
Haptic: Gentle pulse when "Begin" appears
```

### Screen B: Sacred Container

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│                                         │
│                   🔒                    │
│                                         │
│       This space belongs to you.        │
│                                         │
│    What you share here is private,      │
│    encrypted, and seen by no one        │
│    but yourself.                        │
│                                         │
│                                         │
│   ┌─────────────────────────────────┐   │
│   │                                 │   │
│   │  Before we begin, take a        │   │
│   │  breath. Let your shoulders     │   │
│   │  drop. You have time here.      │   │
│   │                                 │   │
│   └─────────────────────────────────┘   │
│                                         │
│                                         │
│         ┌─────────────────┐             │
│         │    I'm Ready    │             │
│         └─────────────────┘             │
│                                         │
│                                         │
└─────────────────────────────────────────┘

Timing: Button appears after 3-second pause
Animation: Subtle breathing rhythm in background
Purpose: Nervous system regulation before vulnerability
```

### Screen C: Question Template

```
┌─────────────────────────────────────────┐
│                                         │
│    ○ ○ ○ ● ○ ○ ○ ○ ○ ○                  │  ← Progress (subtle)
│                                         │
│                                         │
│    What rises in you when you           │
│    think about this transition?         │
│                                         │
│                                         │
│   ┌─────────────────────────────────┐   │
│   │                                 │   │
│   │  A longing to feel beautiful    │   │
│   │  to myself again.               │   │
│   │                                 │   │
│   └─────────────────────────────────┘   │
│                                         │
│   ┌─────────────────────────────────┐   │
│   │                                 │   │
│   │  The memory of being wronged    │   │
│   │  or blamed for what I survived. │   │
│   │                                 │   │
│   └─────────────────────────────────┘   │
│                                         │
│   ┌─────────────────────────────────┐   │
│   │                                 │   │
│   │  A heaviness that comes from    │   │
│   │  losing someone I can never     │   │
│   │  replace.                       │   │
│   │                                 │   │
│   └─────────────────────────────────┘   │
│                                         │
│             ↓ scroll for more           │
│                                         │
└─────────────────────────────────────────┘

Interaction:
- Tap to select (checkmark appears)
- Selected card has subtle glow
- Auto-advances after 0.8s delay (feels intentional, not rushed)
- Can scroll to see all 7 options

Visual:
- Cards are full-width, generous padding
- Question text is larger, options slightly smaller
- No archetype names visible to user
- Soft transition between questions
```

### Screen D: Threshold Pause (Post-Assessment)

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│                                         │
│                                         │
│                                         │
│     You've answered from a deeper       │
│     place—the place that doesn't        │
│     need explanation to know the        │
│     truth of what you feel.             │
│                                         │
│     That alone is part of               │
│     the crossing.                       │
│                                         │
│                                         │
│                                         │
│     Whatever stirred while you          │
│     chose your answers is part          │
│     of this moment.                     │
│                                         │
│                                         │
│                                         │
│         ┌─────────────────┐             │
│         │  Meet Your Guide │            │
│         └─────────────────┘             │
│                                         │
│                                         │
└─────────────────────────────────────────┘

Animation: Text fades in sequentially (1.5s per paragraph)
Mood: Reverent, slowing-down
Button: Appears after all text visible + 2s pause
Purpose: Create anticipation, honor the process
```

### Screen E: Archetype Reveal

```
┌─────────────────────────────────────────┐
│                                         │
│                                         │
│         ┌───────────────────┐           │
│         │                   │           │
│         │                   │           │
│         │    [APHRODITE     │           │
│         │     ARTWORK]      │           │
│         │                   │           │
│         │   Full-screen,    │           │
│         │   fading in       │           │
│         │                   │           │
│         │                   │           │
│         └───────────────────┘           │
│                                         │
│              APHRODITE                  │
│                                         │
│     Your Threshold Is a Return          │
│           to Yourself                   │
│                                         │
│                                         │
└─────────────────────────────────────────┘

Phase 1 (0-3s):
- Screen fades to archetype's palette
- Artwork emerges from center

Phase 2 (3-5s):
- Name appears below artwork
- Threshold statement fades in

Phase 3 (5s+):
- Scroll reveals full archetype description
- "Enter Your Journey" button at bottom

Haptic: Deep pulse when name appears
Audio (optional): Archetype-specific ambient tone
```

## 2.3 Timing & Pacing Guidelines

| Element | Duration | Rationale |
|---------|----------|-----------|
| Welcome screen hold | 3s minimum | Establish atmosphere |
| Container screen | 5s before button | Nervous system settle |
| Question transition | 0.8s | Intentional but not slow |
| Post-selection delay | 0.8s | Confirm choice, breathe |
| Threshold pause | 8-10s total | Create anticipation |
| Reveal animation | 5s | Ceremony requires time |
| Full reveal read | User-paced | Scrollable, no rush |

---

# Part 3: Scoring Algorithm

## 3.1 Scoring Philosophy

The assessment uses **weighted resonance scoring** rather than simple tallying:

1. **Base Points**: Each answer awards points to its primary archetype
2. **Secondary Points**: Some answers have secondary archetype resonance
3. **Question Weighting**: Later questions (more vulnerable) carry more weight
4. **Threshold Intensity**: Certain answer combinations indicate depth of transition
5. **Tie Resolution**: Uses specific hierarchy when archetypes score equally

## 3.2 Complete Question-Answer Mapping

```yaml
questions:
  - id: 1
    text: "What rises in you when you think about this transition?"
    weight: 1.0  # Baseline weight
    options:
      - text: "A longing to feel beautiful to myself again."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "The memory of being wronged or blamed for what I survived."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "A heaviness that comes from losing someone I can never replace."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "A creative stirring that has nowhere to land yet."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "A ferocity that has been waiting its turn."
        primary: { archetype: "morrigan", points: 3 }
        secondary: null

      - text: "A quiet refusal to shrink any further."
        primary: { archetype: "lilith", points: 3 }
        secondary: { archetype: "medusa", points: 1 }

      - text: "A pull toward a future I cannot yet see."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 2
    text: "What part of you feels closest to the surface?"
    weight: 1.0
    options:
      - text: "My softness. I miss her."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: { archetype: "circe", points: 1 }

      - text: "My instinct to protect what is sacred in me."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "My sorrow. It keeps reshaping me."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "My desire to create."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "My wild body."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "My leadership that no longer asks permission."
        primary: { archetype: "lilith", points: 3 }
        secondary: null

      - text: "My wanderer who senses a door opening."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 3
    text: "What past experience is still echoing through your life?"
    weight: 1.2  # Slightly higher - touching wounds
    options:
      - text: "Disappearing inside someone else's needs."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: { archetype: "brigid", points: 1 }

      - text: "Being violated, betrayed, dismissed, or blamed."
        primary: { archetype: "medusa", points: 4 }  # Higher due to intensity
        secondary: null
        intensity_marker: true

      - text: "Losing someone or something that altered the shape of my world."
        primary: { archetype: "circe", points: 3 }
        secondary: null
        intensity_marker: true

      - text: "Silencing my gifts or swallowing my truth."
        primary: { archetype: "brigid", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "Being told to be less powerful than I am."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "Being punished for being myself."
        primary: { archetype: "lilith", points: 3 }
        secondary: { archetype: "medusa", points: 1 }

      - text: "Walking through a long night without a map."
        primary: { archetype: "hekate", points: 3 }
        secondary: { archetype: "circe", points: 1 }

  - id: 4
    text: "What do you quietly crave for your next chapter?"
    weight: 1.2
    options:
      - text: "A life that feels tender and beautiful again."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "A life where no one can touch what I have reclaimed."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "A life that honors my grief without drowning me in it."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "A life woven with expression, creation, and connection."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "A life that lets my fire live in the open."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "A life built entirely on my own terms."
        primary: { archetype: "lilith", points: 3 }
        secondary: null

      - text: "A life guided by deeper meaning."
        primary: { archetype: "hekate", points: 3 }
        secondary: { archetype: "brigid", points: 1 }

  - id: 5
    text: "When you imagine yourself six months from now, what sensations rise?"
    weight: 1.0
    options:
      - text: "Warmth. A soft glow. A sense of coming home."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "Steadiness. Discernment. A gaze that cannot be manipulated."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "Quiet strength. Depth. Breath where there was once ache."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "Inspiration moving through me easily."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "Electricity. Boldness. Clean power."
        primary: { archetype: "morrigan", points: 3 }
        secondary: null

      - text: "Spaciousness. No apology in sight."
        primary: { archetype: "lilith", points: 3 }
        secondary: null

      - text: "Movement. A threshold opening under my feet."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 6
    text: "What kind of support does your soul lean toward?"
    weight: 1.1  # Indicates desired approach
    options:
      - text: "Gentle witnessing without expectation."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: { archetype: "circe", points: 1 }
        support_style: "gentle"

      - text: "A protected space where truth is honored."
        primary: { archetype: "medusa", points: 3 }
        secondary: null
        support_style: "protected"

      - text: "A sanctuary where grief is understood and not rushed."
        primary: { archetype: "circe", points: 3 }
        secondary: null
        support_style: "sanctuary"

      - text: "Women who lift one another without envy."
        primary: { archetype: "brigid", points: 3 }
        secondary: null
        support_style: "sisterhood"

      - text: "Guidance that can hold my power without flinching."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }
        support_style: "fierce"

      - text: "Freedom to lead myself while being deeply respected."
        primary: { archetype: "lilith", points: 3 }
        secondary: null
        support_style: "autonomous"

      - text: "Ritual, travel, and inner guidance woven together."
        primary: { archetype: "hekate", points: 3 }
        secondary: null
        support_style: "ritual"

  - id: 7
    text: "What truth has been whispering in your ear?"
    weight: 1.3  # Higher - truth-telling
    options:
      - text: "I want my own touchstone of beauty again."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "I am done carrying blame that was never mine."
        primary: { archetype: "medusa", points: 4 }
        secondary: null
        intensity_marker: true

      - text: "My grief is a doorway, not a weakness."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "My gifts deserve space."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "I cannot keep dimming my truth."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "My freedom matters more than their comfort."
        primary: { archetype: "lilith", points: 4 }
        secondary: null
        intensity_marker: true

      - text: "Trust the pull. Something is calling me forward."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 8
    text: "What invitation do you feel beneath all the noise?"
    weight: 1.3
    options:
      - text: "Come back to yourself with tenderness."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "Reclaim what was taken."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "Let the sorrow shape me in its own time."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "Let the fire rise and create."
        primary: { archetype: "brigid", points: 3 }
        secondary: { archetype: "morrigan", points: 1 }

      - text: "Let the wildness speak."
        primary: { archetype: "morrigan", points: 3 }
        secondary: null

      - text: "Lead from the bone."
        primary: { archetype: "lilith", points: 3 }
        secondary: null

      - text: "Step into the unknown with intention."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 9
    text: "What part of you is waking after a long sleep?"
    weight: 1.4  # Highest - core identity
    options:
      - text: "My tenderness."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "My unshakeable clarity."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "My quiet, enduring wisdom."
        primary: { archetype: "circe", points: 3 }
        secondary: { archetype: "hekate", points: 1 }

      - text: "My creator."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "My primal voice."
        primary: { archetype: "morrigan", points: 3 }
        secondary: null

      - text: "My untameable self."
        primary: { archetype: "lilith", points: 3 }
        secondary: { archetype: "morrigan", points: 1 }

      - text: "My inner guide."
        primary: { archetype: "hekate", points: 3 }
        secondary: null

  - id: 10
    text: "What do you want your days to feel like from here forward?"
    weight: 1.4  # Highest - future vision
    options:
      - text: "Luminous and alive in small, intimate ways."
        primary: { archetype: "aphrodite", points: 3 }
        secondary: null

      - text: "Protected, sovereign, rooted in truth."
        primary: { archetype: "medusa", points: 3 }
        secondary: null

      - text: "Glimmering with meaning, even in the ache."
        primary: { archetype: "circe", points: 3 }
        secondary: null

      - text: "Expressed, connected, inspired."
        primary: { archetype: "brigid", points: 3 }
        secondary: null

      - text: "Fierce, honest, unapologetically mine."
        primary: { archetype: "morrigan", points: 3 }
        secondary: { archetype: "lilith", points: 1 }

      - text: "Free and self-led."
        primary: { archetype: "lilith", points: 3 }
        secondary: null

      - text: "Purposeful, ritual-filled, guided."
        primary: { archetype: "hekate", points: 3 }
        secondary: { archetype: "brigid", points: 1 }
```

## 3.3 Scoring Algorithm

```typescript
interface AssessmentResponse {
  questionId: number;
  selectedOptionIndex: number;
}

interface ArchetypeScore {
  archetype: string;
  rawScore: number;
  weightedScore: number;
}

interface AssessmentResult {
  primary: string;
  primaryScore: number;
  secondary: string;
  secondaryScore: number;
  allScores: Record<string, number>;
  thresholdIntensity: 'gentle' | 'moderate' | 'deep';
  supportStyle: string;
  intensityMarkers: string[];
}

function calculateArchetypeResult(responses: AssessmentResponse[]): AssessmentResult {
  // Initialize scores
  const scores: Record<string, number> = {
    aphrodite: 0,
    medusa: 0,
    circe: 0,
    brigid: 0,
    morrigan: 0,
    lilith: 0,
    hekate: 0
  };

  const intensityMarkers: string[] = [];
  let supportStyle = 'balanced';

  // Process each response
  for (const response of responses) {
    const question = QUESTIONS[response.questionId - 1];
    const option = question.options[response.selectedOptionIndex];
    const weight = question.weight;

    // Apply primary points
    scores[option.primary.archetype] += option.primary.points * weight;

    // Apply secondary points if present
    if (option.secondary) {
      scores[option.secondary.archetype] += option.secondary.points * weight;
    }

    // Track intensity markers
    if (option.intensity_marker) {
      intensityMarkers.push(option.primary.archetype);
    }

    // Capture support style from Q6
    if (question.id === 6 && option.support_style) {
      supportStyle = option.support_style;
    }
  }

  // Rank archetypes
  const ranked = Object.entries(scores)
    .sort(([, a], [, b]) => b - a)
    .map(([archetype, score]) => ({ archetype, score }));

  // Handle ties
  const primary = resolveTie(ranked[0], ranked[1], responses);
  const secondary = ranked[0].archetype === primary
    ? ranked[1].archetype
    : ranked[0].archetype;

  // Determine threshold intensity
  const intensity = calculateIntensity(intensityMarkers, responses);

  return {
    primary,
    primaryScore: scores[primary],
    secondary,
    secondaryScore: scores[secondary],
    allScores: scores,
    thresholdIntensity: intensity,
    supportStyle,
    intensityMarkers
  };
}

function resolveTie(first: {archetype: string, score: number},
                    second: {archetype: string, score: number},
                    responses: AssessmentResponse[]): string {

  // If not a tie (>2 point difference), return first
  if (first.score - second.score > 2) {
    return first.archetype;
  }

  // Tie-breaker 1: Check Q1 (threshold context)
  const q1Response = responses.find(r => r.questionId === 1);
  const q1Archetype = QUESTIONS[0].options[q1Response.selectedOptionIndex].primary.archetype;

  if (q1Archetype === first.archetype || q1Archetype === second.archetype) {
    return q1Archetype;
  }

  // Tie-breaker 2: Check Q10 (future vision)
  const q10Response = responses.find(r => r.questionId === 10);
  const q10Archetype = QUESTIONS[9].options[q10Response.selectedOptionIndex].primary.archetype;

  if (q10Archetype === first.archetype || q10Archetype === second.archetype) {
    return q10Archetype;
  }

  // Tie-breaker 3: Hierarchy (for true ties)
  // Prioritizes archetypes by therapeutic "urgency"
  const hierarchy = ['medusa', 'circe', 'morrigan', 'lilith', 'aphrodite', 'brigid', 'hekate'];

  for (const archetype of hierarchy) {
    if (archetype === first.archetype || archetype === second.archetype) {
      return archetype;
    }
  }

  return first.archetype;
}

function calculateIntensity(markers: string[], responses: AssessmentResponse[]): 'gentle' | 'moderate' | 'deep' {
  // Count intensity signals
  let intensityScore = markers.length;

  // Check for grief/trauma archetypes in top 2
  const result = calculateArchetypeResult(responses);
  if (['medusa', 'circe', 'morrigan'].includes(result.primary)) {
    intensityScore += 1;
  }

  // Categorize
  if (intensityScore >= 3) return 'deep';
  if (intensityScore >= 1) return 'moderate';
  return 'gentle';
}
```

## 3.4 Edge Case Handling

| Edge Case | Resolution |
|-----------|------------|
| Perfect tie (identical scores) | Use hierarchy: Medusa > Circe > Morrigan > Lilith > Aphrodite > Brigid > Hekate |
| All low scores (no clear signal) | Default to Hekate (crossroads = uncertainty fits) |
| User skips question | Question weight = 0, not counted |
| User changes answer | Only final selection counts |
| Three-way near-tie | Store all three; surface secondary in future |

---

# Part 4: Data Storage & Privacy

## 4.1 Assessment Data Model

```sql
-- Assessment responses (stored for re-evaluation if needed)
CREATE TABLE assessment_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    assessment_version VARCHAR(10) NOT NULL, -- e.g., "1.0"
    completed_at TIMESTAMPTZ DEFAULT NOW(),

    -- Store responses as JSON for flexibility
    responses JSONB NOT NULL,
    -- Example: [{"questionId": 1, "optionIndex": 2}, ...]

    -- Calculated results
    primary_archetype VARCHAR(50) NOT NULL,
    secondary_archetype VARCHAR(50),
    all_scores JSONB NOT NULL,
    threshold_intensity VARCHAR(20),
    support_style VARCHAR(50),

    -- Metadata
    time_to_complete_seconds INT,
    device_type VARCHAR(50)
);

-- Index for quick archetype lookups
CREATE INDEX idx_assessment_user ON assessment_responses(user_id);
CREATE INDEX idx_assessment_primary ON assessment_responses(primary_archetype);
```

## 4.2 Privacy Considerations

| Data Element | Sensitivity | Storage | Retention |
|--------------|-------------|---------|-----------|
| Question responses | Medium | Encrypted at rest | Until account deletion |
| Archetype result | Low | Plain (needed for prompts) | Active |
| Intensity markers | Medium | Encrypted at rest | Until account deletion |
| Completion time | Low | Plain | 90 days |

## 4.3 What We NEVER Do

- ❌ Share assessment data with third parties
- ❌ Use responses for advertising
- ❌ Display archetype to anyone but user
- ❌ Require assessment for basic app access
- ❌ Store unencrypted trauma-related responses

---

# Part 5: Prompt Adaptation Engine

## 5.1 How Assessment Informs Prompts

The assessment generates a **User Resonance Profile** that shapes all future content:

```typescript
interface UserResonanceProfile {
  // From assessment
  primaryArchetype: string;
  secondaryArchetype: string;
  thresholdIntensity: 'gentle' | 'moderate' | 'deep';
  supportStyle: string;

  // Derived from assessment
  woundThemes: string[];        // e.g., ['betrayal', 'loss', 'silencing']
  desireThemes: string[];       // e.g., ['beauty', 'freedom', 'creation']
  bodyRelationship: string;     // e.g., 'disconnected', 'awakening', 'embodied'

  // Updated over time
  currentStage: number;         // 1-5
  daysInJourney: number;
  recentMoods: string[];
  engagementLevel: 'new' | 'engaged' | 'returning';
}
```

## 5.2 Prompt Selection Logic

```typescript
function selectDailyPrompt(profile: UserResonanceProfile): Prompt {
  // Get prompts matching archetype + stage
  let candidates = PROMPTS.filter(p =>
    p.archetype === profile.primaryArchetype &&
    p.stage === profile.currentStage
  );

  // Filter by intensity appropriateness
  if (profile.thresholdIntensity === 'gentle') {
    candidates = candidates.filter(p => !p.isIntense);
  }

  // Avoid recently used
  candidates = candidates.filter(p =>
    !profile.recentPromptIds.includes(p.id)
  );

  // Weight by theme resonance
  candidates = candidates.map(p => ({
    ...p,
    score: calculateThemeResonance(p.themes, profile)
  })).sort((a, b) => b.score - a.score);

  // Select from top 3 (some randomness)
  const index = Math.floor(Math.random() * Math.min(3, candidates.length));
  return candidates[index];
}

function calculateThemeResonance(promptThemes: string[], profile: UserResonanceProfile): number {
  let score = 0;

  for (const theme of promptThemes) {
    if (profile.woundThemes.includes(theme)) score += 2;
    if (profile.desireThemes.includes(theme)) score += 2;
  }

  // Boost if matches support style
  if (promptThemes.includes(profile.supportStyle)) score += 3;

  return score;
}
```

## 5.3 Theme Derivation from Assessment

Based on assessment responses, we derive:

```typescript
function deriveThemes(result: AssessmentResult): {wounds: string[], desires: string[]} {
  const wounds: string[] = [];
  const desires: string[] = [];

  // Map archetypes to typical themes
  const archetypeThemes = {
    aphrodite: {
      wounds: ['disappearance', 'abandonment', 'dimming'],
      desires: ['beauty', 'tenderness', 'pleasure', 'radiance']
    },
    medusa: {
      wounds: ['violation', 'betrayal', 'blame', 'dismissal'],
      desires: ['protection', 'sovereignty', 'truth', 'boundaries']
    },
    circe: {
      wounds: ['loss', 'grief', 'isolation'],
      desires: ['meaning', 'transformation', 'wisdom', 'depth']
    },
    brigid: {
      wounds: ['silencing', 'suppression', 'envy'],
      desires: ['creation', 'expression', 'connection', 'inspiration']
    },
    morrigan: {
      wounds: ['diminishment', 'control', 'taming'],
      desires: ['power', 'wildness', 'fire', 'truth']
    },
    lilith: {
      wounds: ['punishment', 'exile', 'rejection'],
      desires: ['freedom', 'leadership', 'autonomy', 'sovereignty']
    },
    hekate: {
      wounds: ['lostness', 'confusion', 'paralysis'],
      desires: ['guidance', 'meaning', 'ritual', 'direction']
    }
  };

  // Primary archetype themes
  wounds.push(...archetypeThemes[result.primary].wounds);
  desires.push(...archetypeThemes[result.primary].desires);

  // Add secondary themes at lower priority
  if (result.secondary) {
    wounds.push(...archetypeThemes[result.secondary].wounds.slice(0, 2));
    desires.push(...archetypeThemes[result.secondary].desires.slice(0, 2));
  }

  return { wounds, desires };
}
```

---

# Part 6: Result Reveal Ceremony

## 6.1 Archetype Reveal Content

Each archetype has a complete reveal package:

```yaml
aphrodite:
  reveal_sequence:
    artwork: "aphrodite_reveal.png"
    palette_transition:
      from: "#1A1A1A"
      to: "#2A1F1F"  # Warm rose-charcoal
    ambient_sound: "gentle_waves.mp3"  # optional

  name_display: "APHRODITE"

  threshold_statement: "Your Threshold Is a Return to Yourself"

  opening_paragraph: |
    Aphrodite has stepped into your life because you are crossing a threshold
    shaped by longing, tenderness, and the quiet ache of wanting to feel like
    yourself again. There may have been years when you gave too much of your
    energy to a partner, a family, a job, or even a dream that asked more of
    you than it returned. Somewhere along the way your radiance thinned—not
    out of weakness, but out of devotion.

  medicine_statement: |
    Aphrodite arrives to remind you that your beauty is not something that
    lives on the surface. It is the heat in your chest when you are honest
    with yourself. It is the pleasure you allow your own body. It is the glow
    that returns when you stop abandoning your needs and begin tending to
    your own desires again.

  mirror_statement: |
    She brings you back to the mirror—but not to examine flaws or timelines.
    She brings you back so you can remember the woman you were before the
    world asked you to soften your shine.

  threshold_description: |
    Your threshold is one of gentle reclamation. This is a season for choosing
    yourself in small, steady ways. You may feel drawn to warm water, soft light,
    sensual rituals, and environments where your nervous system finally exhales.
    You may long for guidance that feels like being witnessed rather than evaluated.

  closing_blessing: |
    Aphrodite is not asking you to become someone new.
    She is guiding you back to the woman you were before the world dimmed your light.

  first_prompt: |
    Before you begin journaling, Aphrodite invites you to notice:
    What small tenderness could you offer yourself today?
```

## 6.2 Reveal Animation Specification

```typescript
interface RevealAnimation {
  phases: RevealPhase[];
  totalDuration: number;
  haptics: HapticEvent[];
}

const APHRODITE_REVEAL: RevealAnimation = {
  totalDuration: 8000, // 8 seconds

  phases: [
    {
      name: 'palette_shift',
      startMs: 0,
      durationMs: 2000,
      animation: 'fadeBackgroundColor',
      from: '#1A1A1A',
      to: '#2A1F1F'
    },
    {
      name: 'artwork_emerge',
      startMs: 1000,
      durationMs: 3000,
      animation: 'scaleAndFadeIn',
      element: 'goddess_artwork',
      from: { scale: 0.8, opacity: 0 },
      to: { scale: 1, opacity: 1 },
      easing: 'easeOutCubic'
    },
    {
      name: 'name_reveal',
      startMs: 3500,
      durationMs: 1500,
      animation: 'typewriter',
      element: 'archetype_name',
      text: 'APHRODITE'
    },
    {
      name: 'threshold_reveal',
      startMs: 5000,
      durationMs: 2000,
      animation: 'fadeInUp',
      element: 'threshold_statement'
    },
    {
      name: 'content_ready',
      startMs: 7000,
      durationMs: 1000,
      animation: 'fadeIn',
      element: 'scroll_indicator'
    }
  ],

  haptics: [
    { timeMs: 3500, type: 'impact', style: 'heavy' },  // Name appears
    { timeMs: 5000, type: 'impact', style: 'medium' }  // Threshold appears
  ]
};
```

## 6.3 Full Archetype Reveal Content Library

### MEDUSA

```yaml
medusa:
  name_display: "MEDUSA"
  threshold_statement: "Your Threshold Is Born From What You Survived"

  opening_paragraph: |
    Medusa rises for the woman who has known violation, betrayal, dismissal,
    or blame. She comes when you have endured something that should never have
    happened—and then carried the weight of being punished for it. She knows
    what it feels like when harm is twisted into your responsibility, when
    people avert their eyes not because you are monstrous but because your
    truth is too sharp for them to face.

  medicine_statement: |
    She understands the female wound intimately. The ways women sometimes
    turn against women. The ways institutions protect power and abandon the
    vulnerable. The way a body holds memory long after the world has moved on.

    Medusa is not here to reopen the wound. She is here because something in
    you refuses to live in silence anymore.

  threshold_description: |
    This is the season when you rebuild trust in your own perception. When you
    stop carrying shame that was never yours. When your body begins to feel
    like sacred territory again. You may crave solitude, truth, protection,
    or places that honor the story your life has carved into you.

  closing_blessing: |
    Medusa's presence means you are no longer defined by what happened to you.
    You are defined by the power that rose from the ruins.
```

### CIRCE

```yaml
circe:
  name_display: "CIRCE"
  threshold_statement: "Your Threshold Is a Passage Through Grief"

  opening_paragraph: |
    Circe appears when a woman is living with grief that has changed the shape
    of her world. This may be the loss of a parent, a child, a partner, a friend,
    or a future you once believed in with your whole heart. Circe understands
    that grief does not follow a timeline, and it does not ask for permission
    before it remakes you.

  medicine_statement: |
    She knows the quiet ache that settles in the bones, the way memory arrives
    without warning, the way you can be laughing one moment and hollow the next.
    She walks beside the women who feel suspended between the world that was
    and the world that is beginning to form around their loss.

    Circe does not rush you toward healing. She does not promise that sorrow
    will disappear. She stands with you until grief becomes something you can
    carry with tenderness rather than fear.

  threshold_description: |
    If Circe is near, you may crave softness, silence, spaciousness, or rituals
    that give shape to emotions that have nowhere else to go. You may feel drawn
    to landscapes that mirror your inner terrain, or to guidance that holds
    grief as sacred instead of something to be conquered.

  closing_blessing: |
    Circe's presence is a sign that your grief is not an ending.
    It is an initiation that is shaping a wiser, deeper, fiercely compassionate version of you.
```

### BRIGID

```yaml
brigid:
  name_display: "BRIGID"
  threshold_statement: "Your Threshold Is a Creative and Feminine Rising"

  opening_paragraph: |
    Brigid steps forward when a woman feels the stirring of creation inside her.
    Not only the creation of art or work, but the creation of a new self. She
    appears when the old ways of expressing yourself feel too small, when your
    voice has been quiet for too long, or when there is something you are ready
    to bring into the world that requires your full presence.

  medicine_statement: |
    She carries the maiden, the mother, and the crone all at once, and she
    offers them to you not as roles but as expanded states of power. Brigid
    awakens the part of you that wants to speak truth, make beauty, connect
    deeply, and be held in circles where women uplift one another without envy.

  threshold_description: |
    If Brigid is with you, you may feel new ideas forming under your skin,
    new desires rising, or a pull toward expression that feels urgent and
    necessary. You may be craving honest sisterhood, shared fire, and spaces
    where your gifts are not only welcome but amplified.

  closing_blessing: |
    Brigid is a reminder that your creative fire is not a luxury.
    It is your life force asking to be lived.
```

### MORRIGAN

```yaml
morrigan:
  name_display: "MORRIGAN"
  threshold_statement: "Your Threshold Is a Return to Primal Sovereignty"

  opening_paragraph: |
    Morrigan arrives when a woman has reached her limit. When she can no longer
    pretend to be smaller than she is. When her instincts are raw and clear,
    and her body feels like a wild animal stretching awake after years of
    being caged.

  medicine_statement: |
    She comes when truth rises fast and sharp, when boundaries form without
    apology, and when the old ways of silencing yourself feel intolerable.
    Morrigan is the force that clears the path. She is the storm that arrives
    to remove what is no longer aligned.

  threshold_description: |
    If you feel her presence, you may be sensing a surge of energy, an inner
    fire that wants space, or the sudden inability to tolerate anything that
    demands self-betrayal. You may crave wilderness, movement, or a place to
    let your voice rise without restriction.

  closing_blessing: |
    Morrigan doesn't ask you to become fierce.
    She reveals that you always were.
```

### LILITH

```yaml
lilith:
  name_display: "LILITH"
  threshold_statement: "Your Threshold Is a Liberation"

  opening_paragraph: |
    Lilith steps forward when a woman is no longer willing to contort herself
    to be accepted, loved, or allowed. She rises in the threshold where freedom
    becomes more important than approval, and where integrity becomes more
    urgent than harmony.

  medicine_statement: |
    She comes when you are ready to live without apology. When you are ready
    to lead from instinct rather than conditioning. When you are prepared to
    walk away from dynamics that require you to behave in ways that betray
    your own truth.

  threshold_description: |
    If Lilith is guiding you, you may feel an inner spaciousness beginning
    to form, as though you can finally breathe without permission. You may
    feel clarity around your desires, around your values, around the kind
    of people who can walk beside you without trying to tame or manage your light.

  closing_blessing: |
    Lilith walks with the woman who refuses to be punished for her power ever again.
```

### HEKATE

```yaml
hekate:
  name_display: "HEKATE"
  threshold_statement: "Your Threshold Is a Crossroads"

  opening_paragraph: |
    Hekate steps in when a woman senses a path opening beneath her feet—even
    if she cannot yet see where it leads. She is the torchbearer at the doorway,
    the one who understands transitions, travel, endings, beginnings, and the
    liminal spaces between.

  medicine_statement: |
    Her presence often arrives when a woman feels both uncertainty and destiny
    at the same time. When decisions feel weighted with meaning. When she senses
    she is being invited into a life she has not yet fully named.

  threshold_description: |
    If Hekate is guiding your threshold, you may feel pulled toward certain
    places, symbols, or rituals without knowing why. You may be noticing
    synchronicities, dreams, or subtle guidance. You may crave a companion
    who understands how to navigate life's deeper passages without turning
    them into problems to fix.

  closing_blessing: |
    Hekate walks with the woman who is ready to choose her path
    with intention, wisdom, and fire.
```

---

# Part 7: Technical Implementation

## 7.1 React Native Component Structure

```
src/
├── features/
│   └── assessment/
│       ├── screens/
│       │   ├── WelcomeScreen.tsx
│       │   ├── ContainerScreen.tsx
│       │   ├── QuestionScreen.tsx
│       │   ├── ThresholdPauseScreen.tsx
│       │   ├── RevealScreen.tsx
│       │   └── ChapterNamingScreen.tsx
│       │
│       ├── components/
│       │   ├── ProgressDots.tsx
│       │   ├── OptionCard.tsx
│       │   ├── RevealAnimation.tsx
│       │   └── ArchetypeArtwork.tsx
│       │
│       ├── hooks/
│       │   ├── useAssessment.ts
│       │   ├── useScoring.ts
│       │   └── useRevealAnimation.ts
│       │
│       ├── data/
│       │   ├── questions.ts
│       │   ├── archetypes.ts
│       │   └── revealContent.ts
│       │
│       ├── utils/
│       │   ├── scoring.ts
│       │   ├── themeDerivation.ts
│       │   └── tieBreaking.ts
│       │
│       └── types.ts
```

## 7.2 Core Hook: useAssessment

```typescript
// src/features/assessment/hooks/useAssessment.ts

import { useState, useCallback, useMemo } from 'react';
import { QUESTIONS } from '../data/questions';
import { calculateResult } from '../utils/scoring';
import { deriveThemes } from '../utils/themeDerivation';

interface UseAssessmentReturn {
  // State
  currentQuestionIndex: number;
  responses: AssessmentResponse[];
  isComplete: boolean;
  result: AssessmentResult | null;

  // Actions
  selectOption: (optionIndex: number) => void;
  goBack: () => void;
  reset: () => void;

  // Computed
  currentQuestion: Question;
  progress: number;
  canGoBack: boolean;
}

export function useAssessment(): UseAssessmentReturn {
  const [currentQuestionIndex, setCurrentQuestionIndex] = useState(0);
  const [responses, setResponses] = useState<AssessmentResponse[]>([]);
  const [result, setResult] = useState<AssessmentResult | null>(null);

  const currentQuestion = QUESTIONS[currentQuestionIndex];
  const isComplete = currentQuestionIndex >= QUESTIONS.length;
  const progress = (currentQuestionIndex / QUESTIONS.length) * 100;
  const canGoBack = currentQuestionIndex > 0;

  const selectOption = useCallback((optionIndex: number) => {
    const newResponse: AssessmentResponse = {
      questionId: currentQuestion.id,
      optionIndex,
      timestamp: Date.now()
    };

    // Update or add response
    setResponses(prev => {
      const existing = prev.findIndex(r => r.questionId === currentQuestion.id);
      if (existing >= 0) {
        const updated = [...prev];
        updated[existing] = newResponse;
        return updated;
      }
      return [...prev, newResponse];
    });

    // Advance after delay (for animation)
    setTimeout(() => {
      if (currentQuestionIndex < QUESTIONS.length - 1) {
        setCurrentQuestionIndex(prev => prev + 1);
      } else {
        // Calculate final result
        const allResponses = [...responses, newResponse];
        const calculatedResult = calculateResult(allResponses);
        const themes = deriveThemes(calculatedResult);

        setResult({
          ...calculatedResult,
          ...themes,
          completedAt: new Date().toISOString()
        });
      }
    }, 800); // Match animation duration
  }, [currentQuestion, currentQuestionIndex, responses]);

  const goBack = useCallback(() => {
    if (canGoBack) {
      setCurrentQuestionIndex(prev => prev - 1);
    }
  }, [canGoBack]);

  const reset = useCallback(() => {
    setCurrentQuestionIndex(0);
    setResponses([]);
    setResult(null);
  }, []);

  return {
    currentQuestionIndex,
    responses,
    isComplete,
    result,
    selectOption,
    goBack,
    reset,
    currentQuestion,
    progress,
    canGoBack
  };
}
```

## 7.3 Question Screen Component

```typescript
// src/features/assessment/screens/QuestionScreen.tsx

import React, { useRef } from 'react';
import {
  View,
  Text,
  ScrollView,
  Pressable,
  Animated,
  StyleSheet
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { ProgressDots } from '../components/ProgressDots';
import { OptionCard } from '../components/OptionCard';
import { useAssessment } from '../hooks/useAssessment';

export function QuestionScreen() {
  const insets = useSafeAreaInsets();
  const {
    currentQuestion,
    currentQuestionIndex,
    selectOption,
    responses,
    progress
  } = useAssessment();

  const fadeAnim = useRef(new Animated.Value(1)).current;

  // Get current selection for this question (if going back)
  const currentResponse = responses.find(
    r => r.questionId === currentQuestion.id
  );

  const handleSelect = (index: number) => {
    // Fade out animation
    Animated.timing(fadeAnim, {
      toValue: 0.5,
      duration: 300,
      useNativeDriver: true
    }).start(() => {
      selectOption(index);
      // Fade in happens on next question mount
    });
  };

  return (
    <View style={[styles.container, { paddingTop: insets.top }]}>
      {/* Progress indicator */}
      <ProgressDots
        total={10}
        current={currentQuestionIndex}
        style={styles.progress}
      />

      {/* Question */}
      <Animated.View style={[styles.questionContainer, { opacity: fadeAnim }]}>
        <Text style={styles.questionText}>
          {currentQuestion.text}
        </Text>
      </Animated.View>

      {/* Options */}
      <ScrollView
        style={styles.optionsContainer}
        contentContainerStyle={styles.optionsContent}
        showsVerticalScrollIndicator={false}
      >
        {currentQuestion.options.map((option, index) => (
          <OptionCard
            key={index}
            text={option.text}
            selected={currentResponse?.optionIndex === index}
            onPress={() => handleSelect(index)}
          />
        ))}

        {/* Scroll hint */}
        {currentQuestion.options.length > 4 && (
          <Text style={styles.scrollHint}>↓ scroll for more</Text>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#1A1A1A',
  },
  progress: {
    paddingHorizontal: 24,
    paddingTop: 16,
  },
  questionContainer: {
    paddingHorizontal: 24,
    paddingTop: 40,
    paddingBottom: 24,
  },
  questionText: {
    fontFamily: 'Cormorant-Medium',
    fontSize: 24,
    lineHeight: 32,
    color: '#F5F5F0',
    textAlign: 'center',
  },
  optionsContainer: {
    flex: 1,
  },
  optionsContent: {
    paddingHorizontal: 20,
    paddingBottom: 40,
  },
  scrollHint: {
    textAlign: 'center',
    color: '#666',
    fontSize: 12,
    marginTop: 16,
  },
});
```

## 7.4 Reveal Animation Component

```typescript
// src/features/assessment/components/RevealAnimation.tsx

import React, { useEffect, useRef } from 'react';
import { View, Text, Image, Animated, StyleSheet, Dimensions } from 'react-native';
import { useHaptics } from '@/hooks/useHaptics';
import { ARCHETYPE_ASSETS } from '../data/archetypes';

interface RevealAnimationProps {
  archetype: string;
  onComplete: () => void;
}

const { width, height } = Dimensions.get('window');

export function RevealAnimation({ archetype, onComplete }: RevealAnimationProps) {
  const { triggerHaptic } = useHaptics();
  const assets = ARCHETYPE_ASSETS[archetype];

  // Animation values
  const backgroundOpacity = useRef(new Animated.Value(0)).current;
  const artworkScale = useRef(new Animated.Value(0.8)).current;
  const artworkOpacity = useRef(new Animated.Value(0)).current;
  const nameOpacity = useRef(new Animated.Value(0)).current;
  const statementOpacity = useRef(new Animated.Value(0)).current;
  const statementTranslate = useRef(new Animated.Value(20)).current;

  useEffect(() => {
    // Phase 1: Background palette shift (0-2s)
    Animated.timing(backgroundOpacity, {
      toValue: 1,
      duration: 2000,
      useNativeDriver: true,
    }).start();

    // Phase 2: Artwork emerge (1-4s)
    setTimeout(() => {
      Animated.parallel([
        Animated.timing(artworkScale, {
          toValue: 1,
          duration: 3000,
          useNativeDriver: true,
        }),
        Animated.timing(artworkOpacity, {
          toValue: 1,
          duration: 3000,
          useNativeDriver: true,
        }),
      ]).start();
    }, 1000);

    // Phase 3: Name reveal (3.5s)
    setTimeout(() => {
      triggerHaptic('heavy');
      Animated.timing(nameOpacity, {
        toValue: 1,
        duration: 1500,
        useNativeDriver: true,
      }).start();
    }, 3500);

    // Phase 4: Threshold statement (5s)
    setTimeout(() => {
      triggerHaptic('medium');
      Animated.parallel([
        Animated.timing(statementOpacity, {
          toValue: 1,
          duration: 2000,
          useNativeDriver: true,
        }),
        Animated.timing(statementTranslate, {
          toValue: 0,
          duration: 2000,
          useNativeDriver: true,
        }),
      ]).start();
    }, 5000);

    // Complete callback (7s)
    setTimeout(onComplete, 7000);
  }, []);

  return (
    <View style={styles.container}>
      {/* Base dark background */}
      <View style={styles.baseBackground} />

      {/* Archetype palette overlay */}
      <Animated.View
        style={[
          styles.paletteOverlay,
          {
            backgroundColor: assets.palette.background,
            opacity: backgroundOpacity
          }
        ]}
      />

      {/* Artwork */}
      <Animated.Image
        source={assets.artwork}
        style={[
          styles.artwork,
          {
            opacity: artworkOpacity,
            transform: [{ scale: artworkScale }],
          },
        ]}
        resizeMode="contain"
      />

      {/* Name */}
      <Animated.Text
        style={[
          styles.name,
          {
            opacity: nameOpacity,
            color: assets.palette.accent,
          }
        ]}
      >
        {archetype.toUpperCase()}
      </Animated.Text>

      {/* Threshold statement */}
      <Animated.Text
        style={[
          styles.statement,
          {
            opacity: statementOpacity,
            transform: [{ translateY: statementTranslate }],
          },
        ]}
      >
        {assets.thresholdStatement}
      </Animated.Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  baseBackground: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: '#1A1A1A',
  },
  paletteOverlay: {
    ...StyleSheet.absoluteFillObject,
  },
  artwork: {
    width: width * 0.7,
    height: height * 0.4,
    marginBottom: 40,
  },
  name: {
    fontFamily: 'Cormorant-Bold',
    fontSize: 36,
    letterSpacing: 8,
    marginBottom: 16,
  },
  statement: {
    fontFamily: 'Cormorant-Italic',
    fontSize: 20,
    color: '#F5F5F0',
    textAlign: 'center',
    paddingHorizontal: 40,
  },
});
```

## 7.5 Data Persistence

```typescript
// src/features/assessment/utils/persistence.ts

import AsyncStorage from '@react-native-async-storage/async-storage';
import { supabase } from '@/lib/supabase';

interface AssessmentData {
  responses: AssessmentResponse[];
  result: AssessmentResult;
  completedAt: string;
  version: string;
}

// Save locally first (offline-first)
export async function saveAssessmentLocal(data: AssessmentData): Promise<void> {
  await AsyncStorage.setItem(
    'assessment_result',
    JSON.stringify(data)
  );
}

// Sync to server when online
export async function syncAssessmentToServer(
  userId: string,
  data: AssessmentData
): Promise<void> {
  const { error } = await supabase
    .from('assessment_responses')
    .upsert({
      user_id: userId,
      assessment_version: data.version,
      responses: data.responses,
      primary_archetype: data.result.primary,
      secondary_archetype: data.result.secondary,
      all_scores: data.result.allScores,
      threshold_intensity: data.result.thresholdIntensity,
      support_style: data.result.supportStyle,
      completed_at: data.completedAt,
    });

  if (error) throw error;

  // Also update user's active archetype
  await supabase
    .from('user_archetypes')
    .insert({
      user_id: userId,
      archetype: data.result.primary,
      stage: 1,
      is_active: true,
      assessment_scores: data.result.allScores,
    });
}

// Load for returning users
export async function loadAssessmentResult(): Promise<AssessmentData | null> {
  const stored = await AsyncStorage.getItem('assessment_result');
  return stored ? JSON.parse(stored) : null;
}
```

---

# Part 8: Testing & Validation

## 8.1 Scoring Validation Matrix

Test each archetype achieves primary status with consistent answers:

| Test Case | Answers (All Same Archetype) | Expected Primary | Expected Secondary |
|-----------|------------------------------|------------------|-------------------|
| Pure Aphrodite | A-A-A-A-A-A-A-A-A-A | Aphrodite | Circe or Brigid |
| Pure Medusa | B-B-B-B-B-B-B-B-B-B | Medusa | Lilith |
| Pure Circe | C-C-C-C-C-C-C-C-C-C | Circe | Hekate |
| Pure Brigid | D-D-D-D-D-D-D-D-D-D | Brigid | Aphrodite |
| Pure Morrigan | E-E-E-E-E-E-E-E-E-E | Morrigan | Lilith |
| Pure Lilith | F-F-F-F-F-F-F-F-F-F | Lilith | Medusa or Morrigan |
| Pure Hekate | G-G-G-G-G-G-G-G-G-G | Hekate | Circe or Brigid |

## 8.2 Tie-Breaking Validation

| Scenario | Q1 Answer | Q10 Answer | Expected Winner |
|----------|-----------|------------|-----------------|
| Aphrodite/Brigid tie | Aphrodite | Brigid | Aphrodite (Q1) |
| Medusa/Lilith tie | Neither | Lilith | Lilith (Q10) |
| Circe/Hekate tie | Neither | Neither | Circe (hierarchy) |

## 8.3 User Experience Testing

| Test | Method | Success Criteria |
|------|--------|------------------|
| Completion rate | Analytics | >85% complete assessment |
| Time to complete | Analytics | 3-6 minutes average |
| Re-assessment requests | User feedback | <10% request redo |
| Archetype resonance | Survey | >80% feel "accurate" |
| Emotional safety | Qualitative | No reports of feeling judged |

---

# Part 9: Implementation Checklist

## 9.1 MVP Assessment Checklist

- [ ] **Welcome screen** with threshold animation
- [ ] **Container screen** with privacy messaging
- [ ] **Question flow** (all 10 questions)
- [ ] **Option cards** with selection animation
- [ ] **Progress dots** (subtle, non-numerical)
- [ ] **Scoring algorithm** (primary + secondary)
- [ ] **Tie-breaking logic**
- [ ] **Threshold pause** screen
- [ ] **Reveal animation** (all 7 archetypes)
- [ ] **Full reveal content** (all 7 descriptions)
- [ ] **Chapter naming** (optional)
- [ ] **Local persistence** of results
- [ ] **Server sync** of assessment data
- [ ] **User profile creation** with archetype

## 9.2 Phase 2 Enhancements

- [ ] **Re-assessment flow** (after 30+ days)
- [ ] **Archetype shift request** with mini-assessment
- [ ] **Secondary archetype reveal** (show runner-up)
- [ ] **Assessment history** viewing
- [ ] **A/B testing** for question variations

---

*This assessment design document represents collaborative work from the full agent team. Each component has been designed for emotional safety, technical accuracy, and ceremonial weight appropriate to the Threshold Journeys experience.*
