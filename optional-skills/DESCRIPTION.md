# Optional Skills

Official skills maintained by Nous Research that are **not activated by default**.

These skills ship with the qiqiclaw repository but are not copied to
`~/.qiqiclaw/skills/` during setup. They are discoverable via the Skills Hub:

```bash
qiqiclaw skills browse               # browse all skills, official shown first
qiqiclaw skills browse --source official  # browse only official optional skills
qiqiclaw skills search <query>       # finds optional skills labeled "official"
qiqiclaw skills install <identifier> # copies to ~/.qiqiclaw/skills/ and activates
```

## Why optional?

Some skills are useful but not broadly needed by every user:

- **Niche integrations** — specific paid services, specialized tools
- **Experimental features** — promising but not yet proven
- **Heavyweight dependencies** — require significant setup (API keys, installs)

By keeping them optional, we keep the default skill set lean while still
providing curated, tested, official skills for users who want them.
