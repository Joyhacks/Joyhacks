### Adeola Ilori

I build SaaS products, internal tools and automations, and I take over apps that were started in AI builders like Lovable and need to survive real users. I run a small studio, Adeola Forge, from Nigeria and work with clients remotely.

Most of what I ship is React or Next.js on Supabase, with n8n or Make.com for the automation side. The part I care about most is the boring part: row-level security that actually holds, keys that stay on the server, and payments that only grant access after the webhook says so.

#### Open source

- [adeolaforge-saas-starter](https://github.com/Joyhacks/adeolaforge-saas-starter): the Next.js 16 and Supabase starter I begin client builds from. CI fails on tables without RLS and on secrets in client code.
- [secret-guard](https://github.com/Joyhacks/secret-guard): a GitHub Action that catches API keys headed for the browser, like `VITE_OPENAI_API_KEY` or a Supabase service-role key passed to `createClient` in a component.
- [supabase-exposure-check](https://github.com/Joyhacks/supabase-exposure-check): point it at a live site and it reports which Supabase tables the public key can read. Read-only, no project access needed.
- [free-n8n-workflows](https://github.com/Joyhacks/free-n8n-workflows): five importable n8n workflows (uptime monitor, broken link checker, lead form to Sheets, RSS digest with AI summaries, error alerts) with the code nodes under test.
- [instagram-mcp](https://github.com/Joyhacks/instagram-mcp): a remote MCP server so a team can publish to Instagram from Claude, each person to their own account, with retries that never double-post.
- [event-planner](https://github.com/Joyhacks/event-planner): a planner for owambe, traditional weddings and naming ceremonies, with an aso-ebi ledger and a vendor marketplace.

Day to day I work in TypeScript, React, Next.js, Supabase and Postgres, Python and Django, n8n, Make.com, Vercel, GitHub Actions, Capacitor for turning web apps into mobile apps.

Email me at adeola@adeolaforgehq.com or find me on [LinkedIn](https://www.linkedin.com/in/ilori-adeola-joy-7b551a352).
