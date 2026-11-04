# Introduction to System Design Interviews

Notes from [Hello Interview — System Design in a Hurry: Introduction](https://www.hellointerview.com/learn/system-design/in-a-hurry/introduction).

## What is a system design interview?

You get a vague, high-level problem ("Design Uber") and break it down into the infrastructure needed to build it: services, load balancers, databases, caches, queues, etc.

- **Practical, not academic.** Closer to real-world work than LeetCode.
- **No single right answer.** The interviewer is judging *how* you think, not whether you hit a specific design.
- They're looking for three things:
  1. Navigating a complex, ambiguous problem
  2. Reasoning about trade-offs
  3. Communicating your thinking clearly

## When you'll see it

| Level | How common |
|---|---|
| Entry-level | Rare (some exceptions) |
| Mid-level | Common |
| Senior | The norm, and weighted heavily in the final decision |
| Staff+ | Different expectations — see the [Staff-Level System Design](https://www.hellointerview.com/blog/staff-level-system-design) post |

## Types of design interviews

| Type | What you design | Covered here? |
|---|---|---|
| **Product design** | The system behind a product, e.g. "Design Uber" | Yes |
| **Infrastructure design** | An infra component, e.g. "Design a rate limiter" | Yes |
| Low-level (OOP) design | Class structure of a system | No — separate guide |
| Frontend design | Client-side architecture | No — see Great Frontend |
| Applied ML system design | Modeling, features, ML pipelines | No — separate guide |
| ML infra design | Infrastructure for ML systems | No |

Most interviews are **product** or **infrastructure** design. Both need the same building blocks.

## What's expected by level

- **Mid-level:** Complete a working design that meets the requirements. Covering the basics well is enough; less depth expected.
- **Senior:** Move through the basics *quickly*, then spend the saved time on **deep dives** that show real depth.

Everyone is expected to deliver a full design that satisfies the requirements.

## The four things you're graded on

Every company's rubric uses different words, but they all boil down to these four:

| Competency | What they want to see | Example interviewer note |
|---|---|---|
| **Problem Navigation** | Break the problem down, prioritize what matters, keep moving | 👎 "Spent all their time on the User table, never touched the most important part." |
| **Solution Design** | Solve each piece and fit them together cleanly | 👍 "The multi-layer cache was an elegant solution to the massive read volume." |
| **Technical Excellence** | Know current tech and patterns, and how to apply them | 👍 "Strong command of Redis, Elasticsearch, and inverted indexes." |
| **Communication & Collaboration** | Explain clearly, take feedback well, work *with* the interviewer | 👎 "Got defensive when I asked about alternative approaches." |

### 1. Problem Navigation

Often **the most important** competency, and where most beginners struggle.

Common ways to fail:
- Not exploring the problem enough / skipping requirements gathering
- Focusing on trivial parts instead of the interesting ones
- Getting stuck on one piece and not moving forward
- Not delivering a working system by the end

> **Fix:** Use a consistent structure every time — the **Delivery Framework** (next section of the course). It gives you a track to run on.

### 2. Solution Design

Once the problem is broken down, solve each piece and connect them into a coherent whole.

Common ways to fail:
- Weak understanding of core concepts
- Ignoring scaling and performance
- **"Spaghetti design"** — messy, hard-to-follow structure

> Interviewers watch for **memorized answers**. They'll probe your reasoning, push back, or ask about trade-offs. Solid fundamentals beat memorization.

### 3. Technical Excellence

Know best practices, current technologies, and when to use them.

Common ways to fail:
- Not knowing what technologies exist
- Using **outdated approaches** or old hardware assumptions (a lot of material is "stuck in 2015")
- Knowing the tech but not how to apply it to the problem
- Not recognizing common patterns

> Learn the **numbers to know** (latency, throughput, storage) so your decisions reflect modern hardware.

### 4. Communication & Collaboration

The interview doubles as a preview of what you're like as a teammate.

Common ways to fail:
- Explaining complex ideas unclearly
- Being **defensive or argumentative** about feedback
- Getting lost in the weeds instead of working with the interviewer

## How to prepare

- Go through the course **in order**: delivery framework → core concepts → full design problems.
- **Practice, don't just consume.** A common failure: lots of material read, but freezing when it's time to apply it. Do the quizzes and guided practice.
- Full course is ~28 hours; most people spread it over **2–4 months**.
- Don't go too deep — over-the-top depth that would never fit in an interview can be a yellow flag.

## Cheat sheet

| Remember | |
|---|---|
| Goal | Break a vague problem into infrastructure, explain trade-offs, communicate clearly |
| There's no one right answer | They grade your reasoning, not a specific design |
| Mid vs senior | Mid = solid basics. Senior = fast basics + deep dives |
| 4 competencies | Problem Navigation, Solution Design, Technical Excellence, Communication |
| #1 failure mode | No structure → solving the wrong problems. Use the Delivery Framework |
| Avoid | Memorized answers, outdated tech, spaghetti designs, defensiveness |
| Next up | [Delivery Framework](https://www.hellointerview.com/learn/system-design/in-a-hurry/delivery) |
