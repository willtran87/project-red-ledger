extends RefCounted
## The way through each chapter, for the bot.
##   go x y z | get PICKUP | use FLAG (a phone, paper or switch) | wait FLAG [x y z] (and fight meanwhile, or go and stand there) | fight | end
const R := {
	0: [["wait", "tube"], ["use", "notice"], ["go", 33, 0, 0], ["go", 52, 0, 2], ["wait", "blackout"], ["fight"], ["get", "staple_driver"], ["fight"], ["use", "answered"], ["go", 33, 0, 0], ["go", 14.5, 0, -1], ["get", "card_red"], ["fight"],
		["go", 46, 0, 12], ["get", "twin_bore_riveter"], ["fight"], ["go", 27, 0, 24.5], ["wait", "sorting_clear"], ["go", 8, 0, 25], ["fight"], ["go", -1.5, 0, 22.5], ["end"]],
	1: [["go", 5, 0, 10], ["use", "iris2"], ["go", 16, 0, 12], ["get", "audit_repeater"], ["fight"], ["go", 20, 0, -20], ["use", "power"], ["fight"], ["go", 16, 0, -11], ["go", 36, 0, 11], ["go", 50, 0, 2], ["fight"], ["go", 56, 0, 2], ["use", "drained"], ["fight"],
		["go", 50, 0, 20], ["go", 38, -5, 20], ["fight"], ["go", 50, -5, 23], ["go", 58, -5, 23], ["get", "catastrophe_launcher"], ["fight"], ["go", 64, -5, 38], ["wait", "crusher_clear"], ["go", 78.6, -5, 48], ["end"]],
	2: [["use", "ray"], ["go", 14, 0, 0], ["go", 30, 0, 0], ["fight"], ["use", "aisle_a"], ["go", 38, 0, -10], ["fight"], ["go", 36, 0, -27], ["get", "plasma_copier"], ["fight"], ["use", "aisle_b"], ["go", 36, 0, -20], ["fight"], ["go", 32, 0, 0], ["go", 32, 0, 10], ["fight"],
		["get", "card_cyan"], ["fight"], ["go", 36, 0, 20], ["wait", "aisle_clear"], ["go", 48, 0, 0], ["go", 62, 0, 3], ["wait", "reading_clear"], ["use", "iris_read"], ["use", "forgiven"], ["go", 92, 0, 0], ["end"]],
	3: [["go", 14, 0, 0], ["fight"], ["go", 14, 0, -9], ["fight"], ["use", "released"], ["wait", "pool_clear"], ["go", 14, 0, 0], ["fight"], ["go", 14, 0, 8], ["fight"], ["go", 21, 0, 27], ["wait", "terrace_clear"], ["go", 36, 0, 14], ["wait", "legal_clear"], ["get", "card_yellow"],
		["go", 38, 0, 0], ["fight"], ["go", 47.6, 0, 2.6], ["use", "told"], ["wait", "risen", 52, 0, 0], ["wait", "director_clear"], ["go", 63, 0, 0], ["end"]],
	4: [["go", 23, 0, 0], ["fight"], ["get", "binding_engine"], ["wait", "engine_clear"], ["go", 39, 4, -19.6], ["fight"], ["use", "left_gov"], ["go", 39, 0, 16], ["go", 39, -3, 25.4], ["fight"], ["use", "right_gov"], ["go", 52, 0, 0], ["fight"], ["go", 62, 0, 0], ["use", "told"],
		["go", 92, 0, 0], ["wait", "gates_open"], ["deny"], ["use", "turned"], ["stamp", "paid"], ["end"]],
}

## How each undisclosed area is meant to be found. do: story already behind you. at: where you set off from.
##   climb x y z: go straight there, jumping    hit x y z: stamp what is there
const SECRETS := {
	0: [
		{"name": "closet", "do": ["blackout"], "at": [33, 0, 0], "way": [["go", 34.5, 0, 4], ["go", 31, 0, 6.6], ["go", 31, 0, 9.6]]},
		{"name": "lobby", "do": ["blackout"], "at": [46, 0, 2], "way": [["go", 55.2, 0, 0], ["go", 54, 3.2, -9], ["go", 39, 3.2, -9]]},
		{"name": "dock", "do": ["blackout", "sorting_clear"], "at": [8, 0, 25], "way": [["go", 8.4, 0, 17.6], ["go", 2.6, 1.1, 15.6]]}],
	1: [
		{"name": "culvert", "do": ["power"], "at": [36, 0, 0], "way": [["climb", 39.5, -5, -6], ["climb", 39.5, -5, -13], ["climb", 39.5, 0, -18.6]]},
		{"name": "cell", "do": ["power", "drained", "launcher"], "at": [58, -5, 23], "way": [["go", 73, -5, 25.4], ["go", 77, -5, 23.6]]},
		{"name": "press", "do": ["power"], "at": [20, 0, -20], "way": [["go", 28.6, 0, -19.6], ["climb", 30.4, 0.9, -19.6], ["climb", 30.4, 1.8, -18.4], ["climb", 33.2, 3.1, -20.6], ["climb", 33.2, 3.1, -26]]}],
	2: [
		{"name": "index", "do": ["ray"], "at": [6, 0, -8], "way": [["go", 7.8, 0, -13], ["hit", 9.4, 0.8, -13], ["climb", 11.4, 0, -13]]},
		{"name": "nook", "do": ["ray", "aisle_a", "copier", "aisle_b", "card", "aisle_clear", "reading_clear"], "at": [64, 0, 3], "way": [["go", 68, 0, 12], ["hit", 68, 0.8, 14.2], ["climb", 68, 0, 16.6]]},
		{"name": "stacks", "do": ["ray"], "at": [18, 0, 0], "way": [["go", 20, 0, -20], ["climb", 17.8, 0, -21.8]]}],
	3: [
		{"name": "cell", "do": ["released", "pool_clear", "terrace_clear", "legal_clear", "card"], "at": [36, 0, 0], "way": [["go", 41, 0, -2.2], ["hit", 41, 1.5, -3.8], ["climb", 41, 0, -6]]},
		{"name": "trophy", "do": ["released", "pool_clear"], "at": [14, 0, -9], "way": [["go", 25, 0, -12.4], ["hit", 27.2, 0.8, -12.4], ["climb", 30, 0, -12.4]]},
		{"name": "terrace", "do": ["released", "pool_clear", "terrace_clear"], "at": [21, 0, 27], "way": [["go", 35, 0, 28], ["climb", 38.6, 0, 30.8]]}],
	4: [
		{"name": "wax", "do": ["engine", "engine_clear", "left_gov"], "at": [39, 0, 16], "way": [["go", 39, -3, 25.4], ["go", 46.4, -3, 28.4], ["hit", 47.6, -2.2, 29.8], ["climb", 48, -3, 31]]}],
}
