# AI Use - Null Route

We used AI as a helper for planning, debugging and writing, not as a
replacement for our own work. The main resolver modules were written by our
team, and all decisions, testing, experiments and the demo were done by us.
Every piece of AI output was read, run or tested by a team member before it
went into the project. The conversations are submitted with this file.

## Sami

Tool: Claude (claude.ai)

### 1\. Project plan (Nov 12-18)

* **Purpose:** compare the project options, make the plan and schedule according to teammate's availability
* **Material used:** assignment description, our team size and available days
* **Where it was used:** project plan, task split, midterm report
* **Our own work:** we chose Option 2 and the stale answer extension as a
team, decided who does which module, and agreed on the deadlines
* **How we checked it:** the team discussed and agreed on the plan; Sami edited
the midterm report before submitting

### 2\. Repo and lab setup (Nov 18-22)

* **Purpose:** set up the repo, the Docker lab and the starter code
* **Material used:** our plan and module interface (`cache.get`, `upstream.query`, ...)
* **Where it was used:** `docker-compose.yml`, `lab/`, `resolver/listener.py`,
`main.py`, `config.py`, `tests/check\_all.py`
* **Our own work:** Sami created the GitHub repo, added the team, got the lab
running on Windows with Docker and Git Bash, and fixed setup problems on
his own machine (port conflicts, line endings)
* **How we checked it:** ran the lab on our laptops, checked lookups with dig,
ran `check\_all.py`

### 3\. Testing and bug fixes (Nov 24-26)

* **Purpose:** test teammates' merged code, find and fix bugs
* **Material used:** our code, error output, test results
* **Where it was used:** `tests/test\_validate.py`; fixes in `upstream.py`,
`main.py`, `fake\_server.py`, `client.py`, `run\_all.sh`; the test log
* **Our own work:** Sami ran the tests after every merge, noticed the
problems in the output, kept the test log, and talked each fix through with
the teammate who owned the file
* **How we checked it:** `pytest` (26/26 pass), `check\_all.py` (7/7 pass),
re-ran the broken experiments

### 4\. Final experiments (Nov 26-28)

* **Purpose:** summarize the experiment results
* **Material used:** CSVs and logs in `results/1128-0035/`
* **Where it was used:** Results section and charts in the report
* **Our own work:** Sami ran all the experiments (E1-E7, 3 network conditions,
3 runs each) on his machine and decided which numbers mattered for the report
* **How we checked it:** compared every number in the report with the CSV
files; recomputed the medians with our own script

### 5\. Report and README (Nov 28-29)

* **Purpose:** help write and edit the report and README, add citations
* **Material used:** our results, our code, the assignment instructions
* **Where it was used:** report (Intro, Method, Results, Conclusion,
References), `README.md`
* **Our own work:** the findings and conclusions come from our own
experiments; the team reviewed and edited the report and confirmed the
contributions section
* **How we checked it:** checked each RFC reference against rfc-editor.org;
the whole team reviewed the report

### 6\. Demo (Nov 29)

* **Purpose:** make the demo within 5 minute limit
* **Material used:** our code and the numbers shown in the recorded demo
* **Where it was used:** `scripts/demo.sh`
* **Our own work:** Sami decided what to show, recorded the demo, edited the
narration into his own words, and recorded and edited the video
* **How we checked it:** ran `demo.sh` several times; matched every number in
the narration to the recording

## Zoya

Tool: Claude 

1. ### Caching Script (Nov 23rd)
* **Purpose:** Bring me up to speed about the project boilerplate set up by Sami. 
* **AI Assisted Development:** Helped me start a Threading.lock to keep track of requests in the caching script, cache.py. Used claude to author other methods involved in the script
* **Codebase scope:** resolver/cache.py, tests/test\_cache.py
* **Our own work:** I kept a log of AI-assisted development steps and ensured iteration of development through trial and error; incorporating helpers wherever necessary. Container set up
* **How we checked it:** Used unit tests of which 8 passed (2 old + 2 time tests + 4 lock cases).



### 2\. Unit tests (Nov 22nd)

* **Purpose:** Test my cache.py script with good branch coverage
* **AI Assisted Development:** Used AI to write and run tests
* **Codebase scope:** resolver/cache.py, tests/test\_cache.py
* **Our own work:** Used tests to determine trial and error; progress.
* **How we checked it:** Used a codebase native check\_all.py script to ensure everything worked: restarted the resolver container and ran check\_all.py: 5 of 7 before, 6 of 7 after







## Ugo

### 1\. DNS Response Validation (Nov 20-Nov21)

* **Purpose:** understand and implement DNS response validation and troubleshoot security-related issues
* **Material used:** assignment requirements, `resolver/validate.py`, DNS response examples, test code and error output
* **Where it was used:** `resolver/validate.py`, `tests/test\_security.py`
* **Our own work:** I worked through the validation logic, examined the suggested changes, and implemented and adjusted the code in my assigned branch. I also worked through how to check transaction IDs, response sources, DNS questions and answer records
* **How we checked it:** ran `python -m unittest tests.test\_security -v`; all 6 security tests passed

### 2\. Upstream DNS Transport and TCP Fallback (Nov 22-23)

* **Purpose:** implement and troubleshoot upstream DNS communication, including UDP retries and TCP fallback
* **Material used:** `resolver/upstream.py`, DNS query and response examples, test output and error messages
* **Where it was used:** `resolver/upstream.py`, `tests/test\_transport.py`
* **Our own work:** I worked through the upstream query logic, UDP retry behavior, response validation and TCP fallback. I also investigated how DNS message sizes and TCP payload byte counts should be handled
* **How we checked it:** ran `python -m unittest tests.test\_transport -v`; the TCP fallback test passed (1/1), including after the TCP payload byte-count changes

### 3\. Docker and DNS Resolver Setup (Nov 23)

* **Purpose:** get the resolver and upstream DNS service running together in Docker and troubleshoot container configuration
* **Material used:** Docker Compose configuration, resolver settings, container output and DNS service configuration
* **Where it was used:** `docker-compose.yml`, `resolver/upstream.py`, Docker containers for the resolver and Unbound
* **Our own work:** I worked through the Docker commands, reviewed the container configuration and investigated how the resolver communicated with the upstream DNS service
* **How we checked it:** ran `docker compose up -d --build unbound resolver` and checked `docker compose ps`; both the resolver and Unbound containers were running



### 4\. Debugging and Problem-Solving Throughout Development (Nov 22-Nov 23)

* **Purpose:** understand unfamiliar DNS concepts, troubleshoot errors and work through implementation problems instead of blindly copying code
* **Material used:** our source files, terminal output, test results, Docker logs and Git messages
* **Where it was used:** `resolver/validate.py`, `resolver/upstream.py`, `tests/`, `docker-compose.yml` and the GitHub repository
* **Our own work:** I used ChatGPT to explain errors, understand the purpose of different functions and discuss possible fixes. I reviewed the suggestions, made changes in the repository and ran the commands and tests myself. The main implementation decisions and verification were still my responsibility
* **How we checked it:** used the Python unit tests, Docker container status, terminal output and Git status to check whether changes worked as expected. I did not assume a suggested fix was successful without checking it myself



## Bradley

Tool: ChatGPT

### 1\. Git homework and branch workflow (Nov 24-25)

* **Purpose:** get help using Git and GitHub to submit my work through a pull request
* **Material used:** our project repository, my `bradley/scripts` branch, and updates from `main`
* **Where it was used:** Git Bash commands and the GitHub pull request for `bradley/scripts`
* **Our own work:** I used ChatGPT for step-by-step guidance with Git commands. I fetched and merged updates from `origin/main`, reapplied my work, pushed my branch, and created the pull request. The pull request was successfully merged into `main`.
* **How I checked it:** I followed the commands in Git Bash, checked the branch and pull request on GitHub, and confirmed that GitHub reported the pull request as successfully merged.

### 2\. Scripts and experiment work

* **Purpose:** develop and submit my project scripts and experiment outputs
* **Material used:** the project code, network simulation tests, and experiment results
* **Where it was used:** `resolver/logger.py`, `tests/client.py`, `scripts/run\_all.sh`, `scripts/plot.py`, and the result CSVs and charts
* **Our own work:** I completed the thread-safe logger, multi-name/parallel DNS client, network simulation testing, experiment runner, plotting script, and result outputs. ChatGPT helped with guidance during the Git workflow; the implementation and project work were completed and checked by me.
* **How I checked it:** I ran the project tests and experiments and reviewed the resulting outputs.

## What we learned

AI saved us time on setup and debugging, but it was not always right the first
time. For example, the starter lab used port 5353 on our laptops, but on
Windows that port is already taken by mDNS, so the resolver wasn't reachable
until we moved it to 5300. So we only kept what we could run and verify
ourselves.

