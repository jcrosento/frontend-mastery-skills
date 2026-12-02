"""The ways a product's code sets colour, beyond a plain stylesheet: design-system variables, oklch(),
Tailwind classes, theme objects in script files, dark themes, static sites, workspaces."""
import json
import os
import tempfile
import unittest

import helpers
from inspire_lib import colour, cssread, guide, judge, plan, tailwind


def found(line, named=True, wrapped=None, classes=None):
    return [(colour.to_hex(rgb), round(alpha, 2)) for rgb, alpha, _ in cssread.line_colours(line, named, wrapped, classes)]


def near(value, want, within=0.004):
    return colour.distance(colour.rgb_to_oklab(colour.from_hex(value)), colour.rgb_to_oklab(colour.from_hex(want))) <= within


class Notations(unittest.TestCase):
    def test_oklch_and_oklab_are_read(self):
        self.assertEqual(found("--primary: oklch(1 0 0);"), [("#ffffff", 1.0)])
        self.assertEqual(found("--primary: oklch(0 0 0);"), [("#000000", 1.0)])
        self.assertEqual(found("--muted: oklch(98.5% 0 none);"), [("#fafafa", 1.0)])
        self.assertEqual(found("--blue: oklch(54.6% 0.245 262.881);"), [("#155dfc", 1.0)])       # Tailwind 4 blue-600
        self.assertEqual(found("--blue: oklch(0.546 0.245 262.881deg / 40%);"), [("#155dfc", 0.4)])
        self.assertEqual(found("--blue: OKLCH(0.546 0.245 0.7302turn);")[0][1], 1.0)
        for line, want in (("a { color: oklch(62.8% 0.2577 29.23) }", "#ff0000"), ("a { color: oklab(0.628 0.2249 0.1258) }", "#ff0000"), ("a { color: oklab(51.98% -0.1403 0.1077) }", "#008000"), ("a { color: oklch(0.452 0.313 264.05) }", "#0000ff")):
            got = found(line)
            self.assertEqual(len(got), 1, line)
            self.assertTrue(near(got[0][0], want), "%s gave %s" % (line, got[0][0]))

    def test_every_srgb_colour_survives_the_trip_through_oklch(self):
        import math
        import random
        rng = random.Random(3)
        for _ in range(400):
            rgb = [rng.randint(0, 255) for _ in range(3)]
            lab = colour.rgb_to_oklab(rgb)
            text = "oklch(%.5f %.5f %.4f)" % (lab[0], colour.chroma(lab), math.degrees(math.atan2(lab[2], lab[1])) % 360)
            self.assertEqual(found("x: " + text), [(colour.to_hex(rgb), 1.0)], text)

    def test_design_system_triplets_are_read(self):
        self.assertEqual(found("  --primary: 222.2 47.4% 11.2%;"), [("#0f172a", 1.0)])           # shadcn, used as hsl(var(--primary))
        self.assertEqual(found("  --background: 0 0% 100%;"), [("#ffffff", 1.0)])
        self.assertEqual(found("  --ring: 215, 20.2%, 65.1%;"), [("#94a3b8", 1.0)])
        self.assertEqual(found("  --brand: 37 99 235;", wrapped={"--brand": "rgb"}), [("#2563eb", 1.0)])
        self.assertEqual(found("  --brand: 54.6% 0.245 262.881;", wrapped={"--brand": "oklch"}), [("#155dfc", 1.0)])
        self.assertEqual(found("  --brand: 0.546 0.245 262.881;", wrapped={"--brand": "oklch"}), [("#155dfc", 1.0)])

    def test_three_numbers_are_not_a_colour_unless_the_code_uses_them_as_one(self):
        for line in ("--brand: 37 99 235;", "--grid: 1 2 3;", "--radius: 0.5rem;", "--ease: 0.4, 0, 0.2;", "--shadow: 0 1px 2px;", "--font-sans: Inter, sans-serif;", "--size: 12 16 20;"):
            self.assertEqual(found(line), [], line)
        self.assertEqual(found("--grid: 1 2 3;", wrapped={"--brand": "rgb"}), [])

    def test_references_and_browser_side_maths_are_not_mistaken_for_colours(self):
        for line in ("a { color: hsl(var(--primary)) }", "a { color: rgb(var(--brand) / 0.5) }", "a { color: oklch(from var(--brand) l c h) }", "a { color: oklch(var(--brand)) }", "a { color: oklch(calc(1 - 0.2) 0.1 200) }",
                     "const el = document.querySelector('#add')", "$('#fab').show()", "page.locator('#bed')", 'el.closest("#dad")', '<button data-bs-target="#abc">', '<div aria-controls="#fee">'):
            self.assertEqual(found(line, False), [], line)

    def test_basic_colour_names_are_read_in_style_files_only(self):
        self.assertEqual(found("a { color: red; border: 1px solid navy }"), [("#ff0000", 1.0), ("#000080", 1.0)])
        self.assertEqual(found("a { color: red }", False), [])
        for line in ("a { animation: red-pulse 1s }", ".red { margin: 0 }", "a { transition: color 1s }", "a { background: url(red.png) }", "a { grid-area: orange-box }"):
            self.assertEqual(found(line), [], line)


class Classes(unittest.TestCase):
    def read(self, line, version=4):
        return [(colour.to_hex(rgb), alpha, text, dark) for rgb, alpha, text, dark in tailwind.classes(line, tailwind.table(version))]

    def test_palette_classes_become_colours(self):
        self.assertEqual(self.read('<a class="bg-blue-600 text-white">', 3), [("#2563eb", 1.0, "bg-blue-600", False), ("#ffffff", 1.0, "text-white", False)])
        self.assertEqual(self.read('<a class="bg-blue-600">', 4), [("#155dfc", 1.0, "bg-blue-600", False)])
        self.assertEqual(self.read('className="hover:bg-slate-900/40 md:border-t-red-500 from-amber-50 ring-offset-black"', 3),
                         [("#0f172a", 0.4, "hover:bg-slate-900/40", False), ("#ef4444", 1.0, "md:border-t-red-500", False), ("#fffbeb", 1.0, "from-amber-50", False), ("#000000", 1.0, "ring-offset-black", False)])
        self.assertEqual(self.read("@apply bg-emerald-500 dark:bg-emerald-950;", 3), [("#10b981", 1.0, "bg-emerald-500", False), ("#022c22", 1.0, "dark:bg-emerald-950", True)])
        self.assertEqual(self.read('class="data-[state=open]:text-rose-600 group-hover:dark:fill-zinc-50"', 3), [("#e11d48", 1.0, "data-[state=open]:text-rose-600", False), ("#fafafa", 1.0, "group-hover:dark:fill-zinc-50", True)])

    def test_things_that_only_look_like_palette_classes_are_left_out(self):
        for line in ('<img src="/img/bg-white.png">', ".bg-blue-600 { color: inherit }", "text-sm text-center border-2 bg-primary text-foreground", "icon-text-black", "bg-blue-650", "bg-blue-6000", "bg-blues-600", "my-bg-red-500", "#bg-red-500"):
            self.assertEqual(self.read(line), [], line)
        self.assertEqual(self.read("bg-mauve-500", 3), [])       # a name version 3 does not have
        self.assertEqual(len(self.read("bg-mauve-500", 4)), 1)

    def test_both_tables_are_whole(self):
        self.assertEqual(len(tailwind.V3), 22)
        self.assertEqual(len(tailwind.V4), 26)
        for table in (tailwind.V3, tailwind.V4):
            for name, row in table.items():
                steps = row.split()
                self.assertEqual(len(steps), 11, name)
                lights = [colour.rgb_to_oklab(colour.from_hex(step))[0] for step in steps]
                self.assertEqual(lights, sorted(lights, reverse=True), "%s runs light to dark" % name)
        self.assertEqual(tailwind.V3["blue"].split()[6], "2563eb")
        self.assertEqual(tailwind.V4["blue"].split()[6], "155dfc")


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self):
        os.chdir(self.old)
        self.tmp.cleanup()

    def put(self, path, text):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w") as handle:
            handle.write(text)

    def guide(self, name="warm"):
        built = guide.build(name, [helpers.work("a%d.png" % i) for i in range(12)], [], None, date="2026-01-02")
        out = os.path.join("design", "style-guide", name)
        guide.write(built, out)
        return out, {role: token["$value"] for role, token in built["tokens"]["color"].items()}

    def oklch(self, value):
        import math
        lab = colour.rgb_to_oklab(colour.from_hex(value))
        return "oklch(%.5f %.5f %.4f)" % (lab[0], colour.chroma(lab), math.degrees(math.atan2(lab[2], lab[1])) % 360)

    def hsl(self, value):
        import colorsys
        r, g, b = [v / 255.0 for v in colour.from_hex(value)]
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        return "%.3f %.3f%% %.3f%%" % (h * 360, s * 100, l * 100)

    def test_a_tailwind_4_shadcn_project_is_read_and_its_dark_theme_is_set_apart(self):
        self.put("package.json", json.dumps({"dependencies": {"next": "16", "tailwindcss": "4.3.3"}}))
        self.put("src/app/globals.css", '@import "tailwindcss";\n@custom-variant dark (&:is(.dark *));\n@theme inline {\n  --color-clay: oklch(0.47 0.12 40);\n  --font-sans: var(--font-outfit), ui-sans-serif;\n}\n:root {\n  --background: oklch(0.965 0.014 88);\n  --primary: oklch(0.38 0.055 190);\n}\n.dark {\n  --background: oklch(0.145 0 0);\n  --primary: oklch(0.922 0 0);\n}\nbody { color: black }\n')
        self.put("src/app/layout.tsx", 'import { Outfit, Playfair_Display as Serif } from "next/font/google";\nexport default function Layout() { return <body className="bg-blue-600 dark:bg-slate-950 hover:bg-[color-mix(in_oklch,var(--primary),black_5%)]" /> }\n')
        got = cssread.scan(["."])
        self.assertEqual(got["files"], 2)
        self.assertEqual(sorted(got["colours"]), sorted(["#913e20", "#f7f3e9", "#174c49", "#000000", "#155dfc"]))
        self.assertEqual(got["colours"]["#174c49"]["where"], [os.path.join("src", "app", "globals.css") + ":9"])
        self.assertEqual(got["dark"], 3)
        self.assertEqual((got["classes"], got["tailwind"]), (2, [4]))
        self.assertEqual(got["unread"], {"color-mix()": 1})
        self.assertEqual(got["fonts"], {"Outfit": 1, "Playfair Display": 1})
        said = "\n".join(cssread.notes(got, ["."]))
        for words in ("2 Tailwind palette classes", "Tailwind 4", "3 colours inside dark-theme blocks", "color-mix() 1"):
            self.assertIn(words, said)

    def test_a_tailwind_3_project_with_its_colours_in_the_config_is_read(self):
        self.put("package.json", json.dumps({"devDependencies": {"tailwindcss": "^3.4.1"}}))
        self.put("tailwind.config.ts", "export default {\n  theme: { extend: {\n    colors: { brand: { DEFAULT: '#c4623b', dark: 'hsl(18 54% 30%)' }, primary: 'hsl(var(--primary))', ink: 'rgb(var(--ink) / <alpha-value>)' },\n    fontFamily: {\n      sans: ['Inter', 'sans-serif'],\n      display: [\"Fraunces\", 'serif'],\n    },\n  } },\n}\n")
        self.put("app/globals.css", "@tailwind base;\n:root {\n  --primary: 222.2 47.4% 11.2%;\n  --ink: 31 26 16;\n  --radius: 0.5rem;\n}\n@media (prefers-color-scheme: dark) {\n  :root {\n    --primary: 210 40% 98%;\n  }\n}\n.after { color: #123456 }\n")
        self.put("components/Button.tsx", 'export const Button = () => <button className="bg-blue-600 text-white" style={{ fontFamily: "Georgia, serif" }} />\n')
        got = cssread.scan(["."])
        self.assertEqual(sorted(got["colours"]), sorted(["#c4623b", "#763c23", "#0f172a", "#1f1a10", "#123456", "#2563eb", "#ffffff"]))
        self.assertEqual((got["dark"], got["tailwind"]), (1, [3]))
        self.assertEqual(got["fonts"], {"Inter": 1, "Fraunces": 1, "Georgia": 1})

    def test_a_theme_object_in_a_script_file_is_read(self):
        self.put("src/theme.ts", "export const theme = createTheme({\n  palette: {\n    primary: { main: '#1976d2' },\n    background: { default: 'rgb(250, 250, 250)' },\n  },\n  typography: { fontFamily: 'Roboto, sans-serif' },\n});\n")
        self.put("src/theme.test.ts", "expect(theme.palette.primary.main).toBe('#ff00ff')\n")
        self.put("src/types.d.ts", "declare const x: '#00ff00'\n")
        self.put("src/vendor.min.js", "var a='#0000ff'\n")
        self.put("src/Card.stories.tsx", "export const Red = { args: { color: '#ff0000' } }\n")
        got = cssread.scan(["src"])
        self.assertEqual(sorted(got["colours"]), ["#1976d2", "#fafafa"])
        self.assertEqual(got["fonts"], {"Roboto": 1})
        self.assertEqual(got["files"], 1)

    def test_a_site_of_plain_pages_is_read_from_the_root_and_old_copies_are_not(self):
        self.put("index.html", '<style>:root { --ink: #0a1f2c }</style>\n<a href="#faq" style="color:#0a6e7c">x</a>\n<script>document.querySelector("#add").hidden = true</script>\n')
        self.put("tours/index.html", "<style>h1 { color: #0a1f2c }</style>\n")
        self.put("assets/css/style.css", "body { background: #f5efe6; font-family: Fraunces, serif }\n" + "a{color:#777777}" * 400 + "\n")
        for skipped in ("backups/2026/index.html", "design/saved/page.html", "docs/guide.html", "scripts/patch.js", "tests/fixture.html", "node_modules/x/x.css", "dist/app.css", ".cursor/x.css", "Backups/old.css", "functions/api/pay.js", "apps-script/Dialog.html", "src/app/api/mail/route.ts", "server/email.ts"):
            self.put(skipped, "a { color: #ff00ff }\nconst c = '#ff00ff'\n")
        got = cssread.scan(["."])
        self.assertEqual(sorted(got["colours"]), ["#0a1f2c", "#0a6e7c", "#f5efe6"])
        self.assertEqual(got["colours"]["#0a1f2c"]["where"], ["index.html:1", os.path.join("tours", "index.html") + ":1"])
        self.assertEqual((got["files"], got["long"]), (3, 1))
        self.assertIn("1 lines longer than 4000 characters were skipped", "\n".join(cssread.notes(got, ["."])))
        self.assertEqual(sorted(cssread.scan(["backups"])["colours"]), ["#ff00ff"])       # a folder named outright is read

    def test_a_workspace_is_read_through_its_apps_and_packages(self):
        self.put("package.json", json.dumps({"private": True, "workspaces": ["apps/*", "packages/*"]}))
        self.put("apps/web/package.json", json.dumps({"dependencies": {"next": "15", "tailwindcss": "^3.4"}}))
        self.put("apps/web/app/page.tsx", 'export default () => <main className="bg-indigo-600" />\n')
        self.put("packages/ui/src/tokens.css", ":root { --brand: 37 99 235 }\n.btn { background: rgb(var(--brand) / 1) }\n")
        self.put("apps/web/node_modules/x/x.css", "a { color: #ff00ff }\n")
        got = cssread.scan(["apps/web", "packages/ui"])
        self.assertEqual(sorted(got["colours"]), ["#2563eb", "#4f46e5"])
        self.assertEqual(got["tailwind"], [3])
        self.put("apps/admin/package.json", json.dumps({"dependencies": {"tailwindcss": "4.1.0", "@mui/material": "6"}}))
        self.put("apps/admin/src/App.tsx", 'export default () => <main className="bg-indigo-600" />\n')
        whole = cssread.scan(["."])
        self.assertEqual(sorted(whole["colours"]), ["#2563eb", "#4f39f6", "#4f46e5"])       # each app is read with its own Tailwind
        self.assertEqual((whole["tailwind"], whole["libraries"]), ([3, 4], ["MUI"]))
        said = "\n".join(cssread.notes(whole, ["."]))
        self.assertIn("Tailwind 3 and 4", said)
        self.assertIn("This project uses MUI.", said)

    def test_tailwind_version_comes_from_the_project(self):
        self.assertEqual(tailwind.from_deps({}), None)
        self.assertEqual(tailwind.from_deps({"tailwindcss": "~3.3.0", "@tailwindcss/typography": "0.5"}), 3)
        self.assertEqual(tailwind.from_deps({"tailwindcss": "4.3.3"}), 4)
        self.assertEqual(tailwind.from_deps({"tailwindcss": "latest", "@tailwindcss/vite": "^4"}), 4)
        self.assertEqual(tailwind.from_deps({"@tailwindcss/typography": "0.5"}), None)
        self.assertEqual(tailwind.from_texts([]), 4)
        self.assertEqual(tailwind.from_texts(["@tailwind base;"]), 3)
        self.assertEqual(tailwind.from_texts(['<script src="https://cdn.tailwindcss.com"></script>']), 3)
        self.put("index.html", '<script src="https://cdn.tailwindcss.com"></script>\n<p class="text-blue-600">x</p>\n')
        self.assertEqual(list(cssread.scan(["."])["colours"]), ["#2563eb"])
        self.put("package.json", "not json")
        self.assertEqual(list(cssread.scan(["."])["colours"]), ["#2563eb"])
        self.put("package.json", json.dumps({"dependencies": {"tailwindcss": "4.3.3"}}))
        self.assertEqual(list(cssread.scan(["."])["colours"]), ["#155dfc"])

    def test_code_built_on_the_guide_is_ready_in_any_notation(self):
        out, roles = self.guide()
        self.put("src/globals.css", ":root {\n  --canvas: %s;\n  --text: %s;\n  --accent: %s;\n  --border: %s;\n}\n.dark {\n  --canvas: #000000;\n  --text: #ffffff;\n}\n" % (self.oklch(roles["canvas"]), self.hsl(roles["text"]), roles["accent"], self.oklch(roles["border"])))
        self.put("src/Button.tsx", 'export const B = () => <button className="bg-[%s] dark:bg-slate-900 text-[%s]" />\n' % (roles["accent"], roles["on-accent"]))
        status, lines, verdict = judge.judge(out, ["src"])
        self.assertEqual(verdict, "READY", "\n".join(lines))
        self.assertTrue(any("3 colours inside dark-theme blocks or dark: classes were not judged" in line for line in lines))
        self.assertIn("fe-second-eye", lines[-1])

    def test_a_product_full_of_utility_colours_is_never_called_ready(self):
        out, _ = self.guide()
        self.put("package.json", json.dumps({"dependencies": {"tailwindcss": "^3.4.1"}}))
        self.put("src/App.tsx", 'export const App = () => <main className="bg-indigo-600 text-white"><p className="text-indigo-600">x</p></main>\n')
        status, lines, verdict = judge.judge(out, ["src"])
        self.assertEqual((status, verdict), (1, "OFF"))
        off = [line for line in lines if line.startswith("OFF PALETTE")]
        self.assertEqual(len(off), 1)
        self.assertIn("#4f46e5  2 uses  first at %s:1" % os.path.join("src", "App.tsx"), off[0])
        self.assertTrue(any(line.startswith("NOTE Each OFF PALETTE colour is either replaced") and "tokens.proposed.json" in line for line in lines))

    def test_code_whose_colour_cannot_be_read_is_never_called_ready(self):
        out, _ = self.guide()
        self.put("src/App.tsx", 'import { Button } from "@mui/material";\nexport const App = () => <Button color="primary" className="bg-primary text-foreground" />\n')
        self.put("src/app.css", ".a { color: color-mix(in oklch, var(--x), white 20%) }\n.b { color: lch(50% 40 20) }\n")
        status, lines, verdict = judge.judge(out, ["src"])
        self.assertEqual((status, verdict), (1, "OFF"))
        self.assertTrue(any(line.startswith("CHECK fail  colour could be read from the code  0 colours in 2 files") for line in lines), "\n".join(lines))
        self.assertFalse(any("uses only the guide's colours" in line for line in lines))
        self.assertTrue(any(line.startswith("NOTE Not read: color-mix() 1, lch() 1") for line in lines))

    def test_the_ingredients_of_a_mix_are_not_colours_on_the_screen(self):
        self.assertEqual(found("a { color: color-mix(in srgb, #2563eb 20%, white) }"), [])
        self.assertEqual(found("a { color: oklch(from #2563eb calc(l + 0.1) c h); border-color: #111111 }"), [("#111111", 1.0)])
        self.assertEqual(found("a { background: linear-gradient(#fff, color-mix(in oklch, red, rgb(0 0 0) 50%)), #000 }"), [("#ffffff", 1.0), ("#000000", 1.0)])
        self.assertEqual(cssread.without_mixes("a { color: color-mix(in srgb, red, blue")[1], ["color-mix()"])       # an unclosed one ends the line
        self.put("src/a.css", "a { color: color-mix(in srgb, #2563eb 20%, white); fill: rgb(from #2563eb r g b / 50%) }\n")
        self.assertEqual(cssread.scan(["src"])["unread"], {"color-mix()": 1, "relative colours": 1})

    def test_a_component_library_with_its_own_theme_is_named(self):
        out, roles = self.guide()
        self.put("package.json", json.dumps({"dependencies": {"@mui/material": "^6", "antd": "5"}}))
        self.put("src/app.css", "body { color: %s }\n" % roles["text"])
        status, lines, verdict = judge.judge(out, ["src"])
        self.assertEqual(verdict, "READY")
        self.assertTrue(any(line.startswith("NOTE This project uses MUI, Ant Design.") and "was not judged" in line for line in lines))

    def test_a_status_colour_the_product_needs_is_added_by_name_and_shown(self):
        out, roles = self.guide()
        self.put("src/app.css", "body { color: %s }\n.error { color: #b91c1c }\n" % roles["text"])
        self.assertEqual(judge.judge(out, ["src"])[2], "OFF")
        path = os.path.join(out, "tokens.proposed.json")
        with open(path) as handle:
            tokens = json.load(handle)
        tokens["color"]["danger"] = {"$value": "#b91c1c", "$type": "color", "$description": "error text and the delete button"}
        with open(path, "w") as handle:
            json.dump(tokens, handle)
        status, lines, verdict = judge.judge(out, ["src"])
        self.assertEqual(verdict, "READY", "\n".join(lines))
        self.assertTrue(any(line.startswith("NOTE The guide names 1 colour beyond the seven roles: danger.") for line in lines))

    def test_a_plan_reads_the_whole_project_and_never_calls_existing_code_new(self):
        out, roles = self.guide()
        self.put("package.json", json.dumps({"dependencies": {"tailwindcss": "4.3.3"}}))
        self.put("src/app/globals.css", ":root { --background: oklch(0.965 0.014 88); --primary: oklch(0.38 0.055 190) }\n.dark { --background: oklch(0.145 0 0) }\n")
        self.put("backups/old.css", "a { color: #ff00ff }\n")
        status, lines = plan.plan(out, "auto")
        self.assertEqual(status, 0)
        self.assertEqual(lines[0], "PLAN redesign  guide warm  verdict READY")
        self.assertTrue(lines[1].startswith("CURRENT 2 colours in 1 files under the whole project"), lines[1])
        self.assertTrue(any(line.startswith("NOTE 1 colours inside dark-theme blocks") for line in lines))
        self.assertFalse(any("#ff00ff" in line for line in lines))
        self.assertTrue(any(line.startswith("STEP 5") and "--css ." in line for line in lines))

    def test_a_plan_that_cannot_read_the_code_asks_instead_of_guessing(self):
        out, _ = self.guide()
        self.put("src/App.tsx", 'export const App = () => <Button color="primary" />\n')
        status, lines = plan.plan(out, "auto")
        self.assertEqual(status, 2)
        self.assertTrue(lines[0].startswith("PLAN could not tell: 1 code files"))
        self.assertTrue(lines[-1].startswith("NEXT Ask the user"))
        self.assertEqual(plan.plan(out, "new")[0], 0)


if __name__ == "__main__":
    unittest.main()
