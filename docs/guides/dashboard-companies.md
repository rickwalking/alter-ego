# Companies in the personal dashboard

The personal installation can serve more companies. An administrator switches the dashboard between them
([ADR-0033](../decisions/0033-company-tenants-in-one-dashboard.md)), and a company's own users sign in to that company
only ([ADR-0034](../decisions/0034-company-logins-in-the-shared-studio.md)). A company can also have its
[own deployment](../deployment/COMPANY_DEPLOYMENT.md).

There are two kinds of company:

| | Made in the studio | Listed in the settings |
|---|---|---|
| How it starts | An invitation, no code and no deploy | A profile, a starter kit and prompts in the code |
| Its key | `c-` and 12 characters | A name, for example `seguros-de-vida` |
| For | Any subject | A trade with rules of its own, reviewed by somebody |

## Invite somebody

1. **Admin → Companies → Invite someone.** Write the name and the email, and choose the limits to start with.
2. Copy the link and send it. It is shown once, lasts 7 days and works once. **New link** in the list replaces it.
3. The person opens it, answers the questions, creates a password and is in their studio. They change the answers later under
   **Your studio**; that counts for new carousels.

The profile is built from the answers each time ([ADR-0041](../decisions/0041-companies-made-in-the-studio.md)): what the
studio learns later, every company has. The code is in `modules/studio_companies`.

## Limits and pause

**Admin → Companies → Limits** has the carousels per day and month, the pictures and requests to the team per day, the
people and the autopilot. No number is no limit, and 0 is none at all. **All together** is a ceiling over every company.

- A day and a month start at midnight in America/Sao_Paulo. A changed limit counts from the next request on.
- Only a company's own people are counted, never an administrator. Deleting a carousel does not give its place back.
- A picture asked for in the editor counts as a picture and as a request. Approving a step and editing by hand are free.
- What is used up is refused with 429 and a code: `company_daily_limit_reached`, `company_monthly_limit_reached`,
  `company_image_limit_reached`, `company_request_limit_reached`, or `companies_limit_reached` for all together.
- A listed company without limits of its own gets `COMPANY_DAILY_CAROUSEL_LIMIT` carousels a day (5 unless set). On
  production it is a repository variable; the next deploy writes it to the server.
- A new route that costs model calls for a company's people takes its place first: `take_carousel`, `take_request` or
  `take_picture_request`.

**Pause** closes the studio for its people, who read that it is paused. Nothing is deleted, and the owner can still open it.

## List a company in the settings

Set `BUSINESS_PROFILE_TENANTS` to the profile keys, separated by commas, and restart the backend, the worker and the
frontend. All three read it. Empty, the default, means that there are only companies made in the studio.

```
BUSINESS_PROFILE_TENANTS=seguros-teste
```

On production, set the repository variable `BUSINESS_PROFILE_TENANTS`; the next deploy writes it to the server.

Startup fails on an unknown key, the personal one, a repeated one, a draft in production, two companies with one persona
or rubric name, or a list on a company deployment.

Before a company is removed from the list, finish or archive its carousels: without it they are refused, not converted.

## How a request gets its company

The switcher writes the cookie `studio_company`. The backend accepts it only from an administrator and only for a company
that exists here, and answers 403 otherwise. The frontend middleware removes a cookie that is not valid.

The choice decides what a new carousel belongs to and what the lists show. A stored carousel follows
`carousel_projects.business_profile_key`, whatever is chosen. The worker has no choice.

## A company's own users

An administrator picks the company in **Admin → Users → Create user**. It cannot be changed later, and the role is always
editor. The user changes the password at the first sign-in and lands on the company's create screen.

- Every request of theirs works as their company. The switcher's cookie is ignored.
- They reach only the paths in `MEMBER_PATHS` (`api/dependencies/company_choice.py`) and their own account. **A new route
  is closed to them until its path is added there.** Add one only when it can show nothing of the owner or of another
  company.
- A carousel id in the path that is not their company's answers 404. A route that takes a carousel id in the query or the
  body checks it itself.
- A route that loads the user also refuses a company's user whose request the gate did not bind. The gate and the routes
  read the token in one place, `api/middleware/auth.py`.
- An answer never tells whether something of the owner exists: it is that of an unknown id.
- A company's carousel is reviewed by its own people or an administrator, and the owner's material by the owner's people.
- They share the company's carousels: anyone may edit or archive one, only its creator deletes it for good.
- What they use together is limited, see above, because the owner's model accounts pay for it.
- When the company leaves `BUSINESS_PROFILE_TENANTS`, its users are refused with `company_not_served_here`.

## Waiting for generation

Each company has its own line and the lines take turns, so one company's carousels never hold up another company. A step
that a person approved goes before the automatic carousels of the same company. While a step waits, the carousel's page
says so and tells how many run before it, and nothing about whose they are. The clock starts with the work. The rules are
in ADR-0026, the code in `modules/generation_queue/domain/line.py`.

## The studio's own address

Companies can sign in at an address of their own, for example `studio.example.com`, instead of the owner's site. It is
the same installation: users, carousels and rules do not change.

1. In the DNS of the domain, point the name to the server, as the owner's site does.
2. The certificate in `nginx/ssl` must cover the name. nginx answers to any name already.
3. Set `STUDIO_HOST` to the name alone, without `https://`. On production it is a repository variable, and the next
   deploy writes it to the server. Empty, the default, means there is no such address.

There, the pages are sign-in, sign-out, password and the company's studio, and search engines are told to stay out. The
owner's pages lead to the studio and the owner's files are not found. Only a company's own users get in: an administrator
manages companies on the owner's site. The address decides what is shown, never what a user may reach. The API answers on
both addresses, with the same rules.

**Going back to a version without company logins:** deactivate the companies' users first (Admin → Users). Older code does
not know that a user belongs to a company and would treat them as the owner's editors.

## What belongs to whom

| Material | Rule |
|---|---|
| Carousels: list, count, board | Those of the chosen company; with none chosen, the owner's |
| Calendar, queue, analytics, search, documents | The owner's; 403 in a company |
| Personas and rubrics | A company has one of each, told apart by the name in its profile and starter kit; stored with its first carousel |
| Photos and cover generation (`carousel_creator_assets`) | The owner's. A company's carousel can neither list, use, upload nor generate one |
| Saved covers (`carousel_creator_assets.business_profile_key`) | Those of the chosen company, or of the user's own company; with none, the owner's. A company's library is empty until it can generate covers |
| Palettes | The owner's. A company's carousel uses its template's colors |
| Notifications | A company shows those of its own carousels, and the owner's studio shows the others |
| Chat | The owner's. It cannot be opened on, or change, a company's carousel |
| Blog, autopilot, reposts, boosts, Telegram | The owner's |
| Publication and public pages | Off for every company, whatever its profile says |

`carousel_creator_assets.business_profile_key` holds the company of an image; NULL is the personal profile. Read it with
`asset_fits_carousel(asset, project)` or `assets_of(company)`, never by comparing the column. Saved covers go through
`SavedCovers`, which only sees one company ([ADR-0035](../decisions/0035-saved-covers-per-company.md)). Code that uploads,
binds or generates an image for a carousel still calls `refuse_tenant_carousel(project)` first.
