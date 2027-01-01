# Making a provider readable: what to sign in, what to export

Read when the mode is I and a provider of the perimeter could not be read, was read only in part, or the owner asks "what do you need from me". It says, per kind of provider, what gives the map its facts and how to ask for it. The sources and their levels are in `references/stack-map.md`, the model in `references/stack-model.md`.

## 1. The order, always the same

1. **A connector the owner signs in himself, with read scopes.** The session lists which connectors are installed and which are signed in: say which one is installed and not signed in, and which would have to be added. The skill never signs one in, never creates a token and never asks for a credential (`references/safe-operation.md`, section 9). A connector that reaches only part of a provider (the developer side and not the account side, one project and not the organisation) is said so: "read in part", with what the missing part holds.
2. **An export the provider itself produces**, taken by the owner or by whoever administers that account, and put in the internal folder of the perimeter. Level `declared`.
3. **Service notifications** in a mailbox he names: they show that a service exists and which address holds it, nothing inside it. Level `notified`.
4. **His word**, recorded as said and compared with what is read later.

Ask for the least that answers the question. One provider, one request, one line: what to do, where it is found in the provider's own words, what it unlocks.

## 2. What to ask for, per kind of provider

The provider's menus change and are never described from memory: name the export by what it contains, and let the owner find it in the account's settings, or look the current steps up in the provider's own documentation in this run.

| Kind | What a connector with read scopes gives | The export to ask for when there is none | Unlocks |
|---|---|---|---|
| Registrar | Domains with expiry and automatic renewal, name servers, the account each sits in | The list of domains with expiry date, renewal setting and name servers; the contacts of the account | Domains, expiry, who holds the account |
| Name service and edge | Accounts and zones, records, routes, what protects each address, workers and stores with their bindings, members by role, tokens by name and scope | The zone file of each zone; the list of members with roles; the list of tokens with name, scope and last use; the list of access rules | Routes, exposure, environments, roles, machine access |
| Hosting and compute, cloud accounts | Accounts, projects or subscriptions, the inventory of resources with region and labels, services and the images they run, registries, network rules | The inventory of resources of each account or project, with region and labels; the access report: users, groups, roles, service accounts and their keys with creation and last use; the list of registries and repositories of images | Environments, containers, network, roles, machine access |
| Data stores | Instances with region, whether reachable from the internet, the names of users and roles | The list of instances with region and network setting; the list of database users by name | Exposure, region |
| Code host | Organisations, repositories, members by role, whether two-step sign-in is required, installed applications, deploy keys, the **names** of pipeline secrets, deploy environments and their protection rules | The members export with role and two-step status; the list of installed applications and their permissions; deploy keys per repository; the audit of pipeline secrets by name | Roles, two-step, machine access, environments |
| Workspace and mail | Domains, users by administrator role, two-step enrolment and enforcement, third-party applications connected and their scopes | The users list with administrator roles and two-step status; the list of connected applications with scopes; the domains of the workspace | Who administers, two-step, applications with access, services nobody listed |
| Content system | Projects, datasets per environment, members by role, tokens by name, allowed origins | Members and roles per project; tokens by name and permission; datasets | Environments, roles, machine access |
| Monitoring | Organisations, projects, members by role, keys by name | Members and roles; the list of projects; integration tokens by name | Structure, roles |
| AI and automation | The workspace or organisation, members by role, keys by name with last use, connected tools and what each may do | Members and roles; keys by name with last use; the connectors or integrations enabled for the workspace | Roles, machine access, which tools can act |
| Payments | Accounts, team members by role, keys by name and kind, webhook endpoints | Team members and roles; keys by name (restricted or full) with last use; webhook endpoints | Roles, machine access |
| Analytics, design, other | Workspaces, members by role | Members and roles; connected applications | Structure, roles |
| Password manager (a trace, not a provider) | Nothing is read through a connector | Item titles and addresses only, or the owner reading them out. **An export that holds the passwords is not opened** | Services nobody listed |

## 3. What an export may hold, and what is done with it

- **Names, roles, scopes, dates, counts, settings.** Never a password, the value of a key or a token, a recovery code, a session. An export that holds any of them is not opened: the owner is asked for one without, or to read out the columns that matter.
- **It stays in the internal folder of the perimeter**, is read, and is listed under `sources_read` as `provider export` with its date. It is never copied into a repository, a project or a memory, and the model keeps facts from it, not rows of it.
- **Members are counted, not copied.** A members export feeds the counts per role of the model; the list itself is the input of the access review of `onboarding-ops`, which the owner may hand it to.
- **An export ages.** Its date is the `verified` date of everything read from it; the next run asks for a fresh one where the page shows the oldest verification too far back.

## 4. How to say it to the owner

One list in the reply, ordered by what it unlocks, one line each, in plain words:

```
Not read yet, and what would make it readable:
1. <Provider>: the connector is installed and not signed in. Signing it in (read access) shows accounts, zones, routes, members by role and tokens by name.
2. <Provider>: no connector. From the account settings, export the list of users with administrator roles and two-step status, and the list of connected applications. Put both in the internal folder.
3. <Provider>: known only from invoices in the mailbox. Is it yours? If yes, who administers it?
```

Never "I could not check": always which provider, why, and the one step that changes it. What stays unread after that is shown on the page under Not read, and in the counted lines.

## Check lines

`stack map` counts `not read`; `stack map sources` counts the exports read. In the reply: the list of section 4, with every provider under `sources_not_read` in it and none left out.
