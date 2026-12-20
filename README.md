# Kids' Games

Seven simple games for kids, made Thanksgiving 2026 and upgraded December 2026. Open `index.html` for the game list.

- Gobble's Kitchen: cook what Gobble orders, then serve it for a star
- Bramblewood Cottage
- Color Pop
- Treasure Trail: four stops and a treasure chest to open
- Meadow Math
- Pumpkin Bowl
- Honeypaw Baby Party

Each game is a single HTML file in `games/` with no build step. Progress saves in the browser on each device.

`assets/` holds the shared parts: the 3D logo and intro clip (made in Blender, source in `assets/source/`),
and `kit.js` / `kit.css`, which every game loads to stop double-tap zoom and to add the round "all games" button.
