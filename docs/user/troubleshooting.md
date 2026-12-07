# Troubleshooting

When something goes wrong, Pub Analyzer explains it in a notification. Find its title below.

<figure markdown="span">
  ![An error notification](../assets/img/user/notification-error.svg)
</figure>

## Error making report!

**"OpenAlex rejected the request"**
:   Your API key is missing, invalid or out of credits for today. Check the key in the [API key dialog](index.md#your-api-key). If the dialog says `PUB_ANALYZER_API_KEY` is set in your environment, that's the key in use, so check that one instead. If you've used up today's credits, try again once they renew, and choose a shorter [publication date range](reports.md#report-filters) so the report needs fewer requests.

**"The OpenAlex API could not be reached"**
:   Pub Analyzer couldn't connect to OpenAlex. Check your internet connection, and your proxy or firewall if you use one, then try again.

**"Due to a problem with the OpenAlex API"**
:   OpenAlex returned an error. It's usually temporary: try again in a few minutes.

**"The configuration file ... could not be read"** or **"... is not valid TOML"**
:   Pub Analyzer can't use its configuration file. See [Error reading the configuration!](#error-reading-the-configuration) to fix it.

**"The configuration file ... has invalid values"**
:   A setting in the file has the wrong type, such as a key written as a number instead of text. Paste your key in the [API key dialog](index.md#your-api-key) and press **Save** to write it correctly, or write it in quotes yourself: `api_key = "your-key"`.

## Error reading the configuration!

This notification appears instead of the [API key dialog](index.md#your-api-key) when Pub Analyzer can't use its configuration file. The [file's location](../getting_started.md#openalex-api-key) depends on your system.

**"... could not be read"**
:   Make sure your user account can read the file named in the notification.

**"... is not valid TOML"**
:   The file was edited by hand and has a mistake. The notification gives its line and column. Fix it, or delete the file and save your key again from the API key dialog.

## Error saving the API key!

Pressing **Save** in the API key dialog can show this notification. The dialog stays open, so the key you pasted isn't lost.

**"... could not be read"** or **"... is not valid TOML"**
:   Pub Analyzer doesn't replace a configuration file it can't read, so the file is left as it is. Fix it as explained in [Error reading the configuration!](#error-reading-the-configuration), then press **Save** again.

**"... could not be written"**
:   You aren't allowed to write to the file or its directory, or the disk is full. Fix the permissions or free some space, then press **Save** again. Meanwhile, you can set the key in the [`PUB_ANALYZER_API_KEY` environment variable](../getting_started.md#openalex-api-key) instead.

## Search failed!

The same causes as [Error making report!](#error-making-report): check your API key and your connection.

## Error loading author! / Error loading institution!

The profile couldn't be retrieved from OpenAlex. The same causes as [Error making report!](#error-making-report) apply.

## Error loading report!

**"Does not hold a valid AuthorReport"** or **"InstitutionReport"**
:   Most often, the file holds the other kind of report. Choose **Author** or **Institution** to match it, and press **Load Report** again. If it still fails, make sure the file is a complete report exported from Pub Analyzer. The notification names the first problem it found in the file.

**"Cannot load ..."**, asking you to upgrade
:   The report was saved by a newer version of Pub Analyzer. [Update Pub Analyzer](../getting_started.md#installation) and try again.

**"... could not be read"**
:   The file was moved or deleted after you chose it, or you aren't allowed to read it. Choose the file again, or check its permissions.

## Error exporting report!

**"... could not be written"**
:   The directory was moved or deleted after you chose it, you aren't allowed to write to it, or the disk is full. Choose another directory and press **Export Report** again.

**"The PDF could not be typeset"**
:   Most often, this is the first PDF you export and you're offline: Typst needs an internet connection to download its packages the first time. Connect and try again. If it still fails, export the JSON and [report a bug](../help.md).

## Error saving the PDF!

The PDF of a work was downloaded, but it couldn't be saved. The causes are the same as for [**"... could not be written"**](#error-exporting-report) when exporting.

## The PDF doesn't download

Some sites refuse downloads from apps. The notification includes a link: click it to download the PDF from your browser.

## The app doesn't look right

Colors depend on your terminal. If they look wrong, see [Requirements](../getting_started.md#requirements) for the terminals we recommend on each system.

## Still stuck?

See [Help](../help.md) to report a bug or ask a question. Include the version shown at the bottom of the sidebar.
