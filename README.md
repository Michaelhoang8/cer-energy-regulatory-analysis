# Who noticed the leak?

[![Checks](https://github.com/Michaelhoang8/cer-energy-regulatory-analysis/actions/workflows/validate.yml/badge.svg)](https://github.com/Michaelhoang8/cer-energy-regulatory-analysis/actions/workflows/validate.yml)

Pipelines have control rooms full of computers that sound an alarm when something looks wrong. So when a pipe leaks, how often does the alarm catch it? This project answers that with every leak reported to Canada's energy regulator since 2015.

![A cutaway of the ground with a pipe full of dots, one for each leak. The dots fly up to whoever noticed: staff, an alarm, an outsider or a patrol](docs/leaks.webp)

Open [`leaks/index.html`](leaks/index.html) in a browser, make your guess and press **Show me**. Click any dot to read about that leak.

- **Alarms caught 15 leaks in every 100.** People working on site noticed 66, and outsiders such as landowners noticed 12.
- **Alarms do better when a pipe bursts.** They caught 4 of the 8 burst gas and oil pipes.
- **Nobody can say how long most leaks ran.** Of 294 reports that give both times, 220 say the leak was found at the very moment it began.

## A trap in the data

The file starts in 2008, and my first answer was 7 in 100. That was wrong. Before 2015, alarms are named in only 2 of 731 reports, and from 2015 they're named every year. The form almost certainly changed. Counting the old years would have made alarms look half as good as they are, so they're left out, and [a test](tests/test_leaks.py) checks the reason still holds.

## Also in here

**How full are the pipes?** 279,055 daily readings from seven gas pipelines, plus a map of all 2,039 incidents. Open [`reports/dashboard.html`](reports/dashboard.html).

![Gas moved each month at one place on a pipeline, compared with the room in the pipe](docs/flow.png)

**An Excel workbook** with live formulas. Change the yellow cells to count a different set of leaks, or pick any place on any pipe. [Download it](excel/pipes-and-leaks.xlsx).

**A Power BI report** with three pages and 15 measures. Open [`powerbi/native/CER_Energy_Analysis.pbip`](powerbi/native/CER_Energy_Analysis.pbip) in Power BI Desktop and press Refresh. [More screenshots](docs/screenshots/native-powerbi.md).

![The Power BI report open in Power BI Desktop](docs/screenshots/08-powerbi-flow.png)

## Run it

You need Python 3.13, with nothing to install. All the data is included.

```sh
python scripts/verify_source.py     # are the source files intact?
python src/build.py                 # database, tables and dashboard
python -m leaks.data                # pull out the leaks
python -m leaks.build               # rebuild the page
python src/build_powerbi.py         # rebuild the Power BI project
python -m unittest discover -s tests -v
```

The workbook needs one extra: `pip install openpyxl`, then `python scripts/build_workbook.py`.

[Automated checks](.github/workflows/validate.yml) do all of this on Windows and Linux. They count the leaks a second time in SQL, compare Power BI's own results with Python's, and fail if a rebuilt file differs.

<details>
<summary>Good to know</summary>

- These are pipelines that cross a provincial or national border. Pipelines inside one province have their own regulator.
- Most leaks happen at stations, where staff are around, and many are tiny. A small leak may never trip an alarm.
- The counts can't rank companies, because the file doesn't say how much pipe each one runs.
- Twelve of the 20 burst pipes carried water or paper pulp for one mill. They count under "All leaks" but not under the pipe and burst buttons.
- A pipe can be "over 100% full". The capacity is an estimate, so that isn't a rule broken.
- 7,842 days have no capacity and 1,602 have no flow. They stay blank and are never treated as zero.
- The two incident files the regulator publishes agree on all 2,039 incidents. 43 of them sit outside the province the report names, or too close to the border to tell.

More detail: [methods](docs/methodology.md), [findings](reports/findings.md), [how the data is looked after](docs/governance.md), [Power BI model](powerbi/README.md).

</details>

Data: [incidents](https://open.canada.ca/data/en/dataset/7dffedc4-23fa-440c-a36d-adf5a6cc09f1) and [gas flow](https://open.canada.ca/data/en/dataset/dc343c43-a592-4a27-8ee7-c77df56afb34) from the Canada Energy Regulator, [boundaries](https://open.canada.ca/data/en/dataset/443e98f0-a461-45ab-8fa2-57645b3efbb5) from Natural Resources Canada, downloaded on 24 November 2026. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada/). Not affiliated with either. The code is [MIT licensed](LICENSE). Typefaces: Grandstander and Atkinson Hyperlegible Next (SIL Open Font License).
