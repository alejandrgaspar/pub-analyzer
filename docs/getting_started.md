# Getting started

Thanks for giving us a chance :partying_face:. To get started, you need a minimum knowledge of the terminal to install and launch the application. Don't worry, it's actually very simple. If you think you need to review some concepts, we recommend that you read this [first steps guide](https://realpython.com/terminal-commands/){target=_blank} from Real Python.

## Requirements

Pub Analyzer requires **Python 3.11 or later**. You can download Python from [python.org](https://www.python.org/downloads/){target=_blank}. If you don't have Python, or your system has an older version, we recommend installing Pub Analyzer with [uv](https://docs.astral.sh/uv/){target=_blank} instead. It downloads a suitable version of Python for you, separate from your system's Python. See the uv option under [Installation](#installation).

!!! warning "For Windows users: `The term 'pip' is not recognized as the name of a cmdlet, function...`"
    This error can occur when Python was installed without selecting **Add Python to PATH**.

    :wrench: **Quick fix:** Reinstall Python and select **Add Python to PATH** during installation. See the [Python installation guide](https://docs.python.org/3/using/windows.html#:~:text=On%20the%20first%20page%20of,pip%20for%20the%20package%20installer.){target=_blank} for details.


Pub Analyzer is a **cross-platform** app, this means it runs on Linux, macOS, and Windows. But the rendering of colors within the application depends on the **terminal** you use. If this is not a problem for you, any terminal will do the job, otherwise, more details below.

### Linux
All Linux distributions come with a terminal emulator that can run Pub Analyzer properly. Nothing to worry about here.

### MacOS
The default Terminal app is limited to 256 colors, resulting in inaccurate color representation (Trust me, the app doesn't look good at all :melting_face:). So we recommend that you use [Ghostty](https://ghostty.org){target=_blank}.

### Windows
There's really not much to say. You should definitely go straight for the new [Windows Terminal](https://apps.microsoft.com/store/detail/9N0DX20HK701){target=_blank}, you will have a better experience.

## Installation

Choose your preferred installation tool and run its command in the terminal:

=== "pip"

    ```
    python -m pip install pub-analyzer
    ```

    To keep the installation separate from other Python projects, use a virtual environment created with [venv](https://docs.python.org/3/library/venv.html){target=_blank}.

=== "uv"

    ```
    uv tool install pub-analyzer
    ```

    [uv](https://docs.astral.sh/uv/){target=_blank} installs the app in its own isolated environment and downloads a suitable version of Python if needed. To try the app without installing it, run `uvx pub-analyzer`.

=== "Poetry"

    ```
    poetry add pub-analyzer
    ```

    [Poetry](https://python-poetry.org/){target=_blank} adds Pub Analyzer to the project in the current directory and installs it in that project's environment.

We keep dependencies to a minimum. Pub Analyzer is still in early development, so significant changes may occur between releases.

To update to the latest release, use the command for your installation tool:

=== "pip"

    ```
    python -m pip install -U pub-analyzer
    ```

=== "uv"

    ```
    uv tool upgrade pub-analyzer
    ```

=== "Poetry"

    ```
    poetry add pub-analyzer@latest
    ```

    `poetry update` stays within the project's existing version constraint. For Pub Analyzer, that range stops before the next minor version.

## Run it

Everything is ready to go :rocket:. Open the app with the following command:

=== "pip"

    ```
    python -m pub_analyzer
    ```

=== "uv"

    ```
    pub-analyzer
    ```

=== "Poetry"

    ```
    poetry run pub-analyzer
    ```

You should see the following:

```{.textual path="pub_analyzer/main.py" columns=90}
```

## OpenAlex API key

Pub Analyzer builds reports from the [OpenAlex](https://openalex.org){target=_blank} API, and **OpenAlex has required an API key on every call since February 2026**. Without one you get a small daily allowance that runs out before even a modest report finishes, so you need a key to use Pub Analyzer.

Get a free key at [openalex.org/settings/api](https://openalex.org/settings/api){target=_blank}, then click the **API key** button at the bottom of the sidebar, paste the key and press **Save**.

The key is saved in the Pub Analyzer configuration file, which you can also edit by hand:

```toml
api_key = "your-key"
```

The file is stored at:

| Platform      | Path                                          |
| ------------- | --------------------------------------------- |
| Linux & macOS | `~/.config/pub-analyzer/config.toml`          |
| Windows       | `%APPDATA%\pub-analyzer\config.toml`          |

On Linux and macOS, `$XDG_CONFIG_HOME/pub-analyzer/config.toml` is used instead when `XDG_CONFIG_HOME` is set. The file is read every time a report is built, so there is no need to restart the app after editing it.

Alternatively, set the `PUB_ANALYZER_API_KEY` environment variable, which takes precedence over the configuration file:

```bash
export PUB_ANALYZER_API_KEY="your-key"
```

!!! Danger "Keep your key private"
    The key is sent to OpenAlex as a query parameter. Pub Analyzer never writes it to its logs, but treat it like a password: do not commit it, and do not paste it into bug reports.

## Need help?

See the [User Guide](./user/index.md) for help using the app, or the [Dev Guide](./dev/index.md) to generate reports from Python. For questions and support, visit [Help](./help.md).
