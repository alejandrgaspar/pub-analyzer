# Loading saved reports

Open a report you [exported as JSON](export.md) from **Load report** in the sidebar. Loading a report is much faster than building it again, works offline and doesn't use any OpenAlex credits.

You can load:

- Reports you exported from the app.
- Reports a colleague exported and sent you.
- Reports made with the [Python library](../dev/files.md#json), which uses the same format.

<figure markdown="span">
  ![The Load report page](../assets/img/user/load-report.svg)
</figure>

1. Click the box on the left and choose the report file. Only folders and `.json` files are listed, starting from your home directory.
2. In the selector next to it, choose the kind of report the file holds: **Author** or **Institution**.
3. Press **Load Report**.

<figure markdown="span">
  ![Choosing a report file](../assets/img/user/load-file-picker.svg)
</figure>

In the file list, click a folder, or select it with the arrow keys and ++enter++, to open it. Click a file, or press ++enter++ on it, to choose it, then press **Done**.

The report opens just as it was when you exported it, abstract fixes included. You can read it, [edit an abstract](works.md#abstract) or export it again. For newer data from OpenAlex, or different dates, [build a new report](reports.md).

!!! tip "Large reports"
    Reports of prolific authors and institutions can take hundreds of megabytes. Loading one can take a few seconds and several times its size in memory.

If the file can't be loaded, an **Error loading report!** notification explains why. The most common reasons are choosing the wrong kind of report, and a report saved by a newer version of Pub Analyzer. See [Troubleshooting](troubleshooting.md#error-loading-report).
