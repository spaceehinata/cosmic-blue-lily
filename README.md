# Cosmic Blue Lily

A glowing, particle-based lily that grows from a tiny golden seed, blooms in electric blue and violet, then slowly wilts and disappears.

Built with **Python, NumPy, Pillow, and Pygame**.

![Cosmic Blue Lily Preview](Lily.gif)

## Features

- **Seed Animation:** A small golden seed falls into the soil and disappears beneath the surface.
- **Procedural Growth:** A stem emerges, leaves grow, and six detailed lily petals unfold.
- **Particle Effects:** Glowing petals, drifting particles, and a dark cosmic background.
- **Natural Wilting:** Petals and leaves gradually fall as the flower fades and eventually disappears.
- **Interactive 3D View:** Explore the flower from different angles using the mouse or keyboard.
- **Animation Controls:** Change speed, pause, restart, or trigger wilting manually.
- **GIF Export:** Generate a short preview or export the full animation.

## Technologies

- **Python** — Animation logic and application
- **NumPy** — Particle coordinates and geometric transformations
- **Pillow** — Image rendering, glow effects, and GIF export
- **Pygame** — Interactive window and keyboard/mouse controls

## Installation

Python 3.11 is recommended.

Install the required dependencies:

```bash
python -m pip install -r requirements.txt
```

## Running the Application

Start the interactive animation:

```bash
python Lily.py
```

The animation opens in a separate window and plays through the flower's complete life cycle.

Camera rotation is fully manual. There is no automatic 3D rotation.

## Controls

| Control | Action |
|---|---|
| Mouse drag | Rotate the 3D view |
| Left / Right arrows | Rotate the flower |
| Up / Down arrows | Adjust animation speed |
| Space | Pause / Resume |
| W | Trigger wilting |
| R | Restart animation |
| S | Save screenshot |
| Esc | Exit |

## Export Animation

Generate a short GIF preview:

```bash
python Lily.py --preview
```

Export the complete animation:

```bash
python Lily.py --gif
```

Generated GIF files are saved in the project directory.

## How It Works

The lily is created using thousands of individually positioned particles rather than a conventional 3D model.

NumPy generates curved petal, leaf, and stem geometries. Perspective projection makes it possible to view the flower from different angles.

Pillow renders the particles, colors, and soft lighting, while Pygame manages the animation window and user interaction.

The animation follows a procedural life cycle, from the falling seed to the flower's final disappearance.

## Project Structure

```text
cosmic-blue-lily/
├── Lily.py
├── README.md
├── requirements.txt
├── .gitignore
└── Lily.gif
```

## Customization

Animation timing, resolution, colors, and growth behavior can be adjusted in `Lily.py`.

Parameters such as `WIDTH`, `HEIGHT`, `GROW_SECONDS`, `WILT_SECONDS`, and `PALETTE_BLUE` can be modified to create different visual styles.
