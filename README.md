<a href="https://highsoulstudio.com/">
  <img src="./assets/header.svg" alt="HIGHSOUL STUDIO: Information into understanding, ideas into usefulness." width="100%">
</a>

We use AI to explore information, organize complex topics,<br>and make content and digital tools that help people.

[Visit the studio](https://highsoulstudio.com/)

## What we make

| | HIGHSOUL AI STUDIO | TOODDAE |
|---|---|---|
| **Type** | Content project | Product project |
| **What** | Explains AI news, the technology behind it and how to use it, based on original sources | Local-first tool linking tasks, routines, a daily timeline and Markdown records |
| **Principle** | Every key claim links to its source and check date | Your data stays in your folder. AI is optional |

## How we work

```mermaid
flowchart LR
    A([Explore]) --> B([Organize]) --> C([Make]) --> D([Review & improve])
    D -.->|improve step by step| A
    classDef s fill:#1e293b,stroke:#38bdf8,color:#f8fafc;
    class A,B,C,D s;
```

## How we build

```mermaid
flowchart LR
    subgraph Desk["Workspace"]
        OS["macOS"] --- Aside["Aside"]
    end
    subgraph AI["AI"]
        Claude["Claude"]
    end
    subgraph Code["Code and collaboration"]
        GH["GitHub"]
        SL["Slack"]
    end
    subgraph Auto["Automation"]
        N8N["n8n"]
    end
    subgraph Prod["Production"]
        V["Vercel<br/>web and hosting"]
        S[("Supabase<br/>database")]
    end
    Desk --> Claude
    Claude --> GH
    Desk --> SL
    Desk --> N8N
    GH -->|push| V
    V <--> S
    V --> Site(["highsoulstudio.com"])
    classDef n fill:#0f172a,stroke:#a78bfa,color:#f8fafc;
    class OS,Aside,Claude,GH,SL,N8N,V,S,Site n;
```

<details>
<summary><b>Principles</b></summary>

- **Usefulness**: start from what helps people, not from AI itself
- **Context**: understanding matters more than volume
- **Real work**: describe real work, not exaggerated futures
- **Evidence**: stay faithful to original sources

</details>

<div align="center"><sub>© HIGHSOUL STUDIO</sub></div>
