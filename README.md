# AeroCO2
![Python](https://img.shields.io/badge/Python-3.12-blue) ![Streamlit](https://img.shields.io/badge/dashboard-Streamlit-red) ![OpenAP](https://img.shields.io/badge/flight_model-OpenAP-green)
Software tool for evaluating the CO₂ reduction potential of lighter and more energy-efficient aircraft cabin components.

# About

AeroCO2 calculates how much fuel and CO₂ can be saved on a reference long-haul flight when cabin components become lighter or use less power. The Boeing 787 is the preferred reference aircraft.
> [!WARNING]
> The total fuel has not been validated against real flight data.

# Current status

The dashboard calculates the effect of cabin mass and power on fuel and CO₂
for 32 aircraft types. The total fuel has not been validated yet, and some
input values are assumptions (see "Data and assumptions").
# Requirements
- Python 3.12 or newer
- pip
- Git
- Runs on Windows, macOS and Linux

# Setup
Clone the repository:
``` bash
git clone https://github.com/aeroco2-tpse/AeroCO2.git
cd AeroCO2
```

Create and activate a virtual environment:

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows**
```bash
python -m venv .venv
.venv\Scripts\activate
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

# Usage

From the project root, with the environment active:

```bash
streamlit run src/aeroco2/app.py
```

The dashboard opens in the browser. Choose an aircraft and cabin in the
sidebar, change the cabin components, and read the fuel and CO₂ savings.

# Project structure

```
.
├── data/
│   ├── cabin_configurations.csv   # cabin layouts per airline
│   └── cabin_components.csv       # mass, power and duty cycle per component
├── docs/                          # Sphinx documentation
├── src/
│   └── aeroco2/
│       ├── app.py                 # Streamlit dashboard
│       ├── scenario.py            # compares baseline and adjusted cabin
│       ├── flight_model.py        # flight simulation with OpenAP
│       ├── calculations.py        # cabin mass, power and OEW
│       └── cabin.py               # CabinConfig class
├── tests/
├── requirements.txt               # Python dependencies
└── README.md
```

# Data and assumptions

* **Flight data:** generated with the OpenAP flight generator, from take-off
  to landing. The chosen distance is the cruise distance; climb and descent
  are added.
* **Take-off mass:** calculated from OEW, payload, reserve and trip fuel.
* **OEW:** taken from OpenAP and assumed to include the baseline cabin.
* **Payload:** entered by the user as passengers, weight per passenger and cargo.
* **True airspeed:** equal to ground speed, because no wind is assumed.
* **Cabin power:** converted to fuel with the shaft power method of
  Scholz et al. (2013). Duty cycles and thrust ratios are assumptions.
* **CO₂ factor:** 3.16 kg CO₂ per kg of fuel (ICAO).
* **Not included:** taxi, ground power and wind.

# Documentation 

The API documentation is generated from the docstrings in `src/aeroco2` with
[Sphinx](https://www.sphinx-doc.org/). Building it requires Python 3.12 or newer.

From the project root, install the documentation dependencies and build the HTML pages:

```bash
pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build
```

Then open `docs/_build/index.html` in a browser. The `docs/_build/` folder is not
tracked by Git.

If you add a new module, regenerate the API pages before building:

```bash
sphinx-apidoc -f -o docs/api src/aeroco2 src/aeroco2/app.py src/aeroco2/main.py
```

`app.py` and `main.py` are excluded because they run code when they are imported.

New functions and classes should use the same Google-style docstring format
(summary, `Args:`, `Returns:`, `Raises:`). The CI builds the documentation with
warnings treated as errors, so malformed docstrings fail the pull request.

## Acknowledgements

The calculation in `main.py` is adapted from the OpenAP examples and documentation ([github.com/junzis/openap](https://github.com/junzis/openap), [openap.dev](https://openap.dev)). The example flight data in `data/` also comes from the OpenAP repository.

> Sun, J., Hoekstra, J. M., & Ellerbroek, J. (2020). OpenAP: An open-source aircraft performance model for air transportation studies and simulations. *Aerospace*, 7(8), 104.

## License

This project builds on OpenAP and is released under the GNU Lesser General Public License v3.0 (LGPL-3.0).

## Team

Florian Müller, Hubert Tanuwidjaja, Olga Makarova, Reyvaldo Siahaan, Timon Hellenthal

- **Client:** Mariia Halchynska, M.Sc. (FSR, TU Darmstadt)
- **Team supervisor:** Merha Imran
- **Contact:** olga.makarova@stud.tu-darmstadt.de


TPSE WiSe 2026/27, TU Darmstadt


A first runnable prototype in our target stack (Python, pip, OpenAP, pandas). The script src/aeroco2/main.py loads an example flight (Airbus A319, OpenSky data from data/), calculates the fuel burn minute by minute with the OpenAP fuel model, converts it to CO₂ and plots the fuel flow over time. The code is adapted from the OpenAP examples. 

How to build and start it: Described in README.md in our repository (https://github.com/aeroco2-tpse/AeroCO2), sections "Setup" and "Usage". In short: with Python 3.11 or newer, create a virtual environment (python -m venv .venv), activate it (macOS/Linux: source .venv/bin/activate, Windows: .venv\Scripts\activate), run pip install -r requirements.txt, then start with python src/aeroco2/main.py.