-- Vice Wraps Extras: decal packs and the community's wraps. An add-on for Vice Wraps (GTA VI 1.0.2.1, VISE, offline story mode).
-- It doesn't change Vice Wraps: remove this file and plugins/vice-wraps-extras.asi, and it is as it was.
-- The files, the pictures and the internet are the plugin's work; this is the menu.
--
--   DELETE opens and closes it. Everything in it is done with the mouse. You can pick another key here:
local OPEN_KEY = "DELETE"

local VERSION = "1.0"
local ok_ui, UI: any = pcall(function()
    return require("vice_ui") -- from Vice Wraps: the logo and the buttons
end)
if not ok_ui then
    vise.log("[Extras] Vice Wraps isn't here (scripts/lib/vice_ui.luau). Install it first")
    return
end

type Paint = { number }
type Wrap = { id: string, car: string, model: string, name: string, by: string, decals: number, have: boolean }
type Decal = { name: string, pic: string, ratio: number, have: boolean }
type Pack = { name: string, by: string, count: number, have: number, d: { Decal } }

local W, HEAD = 540, 56
local ROWS, CELLS, PACKS = 5, 8, 6
local clock = 0.0
local visible, opened, lease = false, 0.0, 0.0
local page = 2 -- 1 community, 2 decal packs
local open_pack = 0 -- 0: the list of packs
local sharing = false -- picking one of your own wraps
local mine_only = true -- only the wraps for the car you are in
local from = { wraps = 0, packs = 0, decals = 0, mine = 0 }
local wraps: { Wrap }, packs: { Pack }, pics: { [string]: string }, asked_pic: { [string]: boolean } = {}, {}, {}, {}
local coming: { Wrap }, coming_packs: { Pack } = {}, {}
local listed: string? = nil -- why there is no list, or "" when there is one
local loading, packs_loading = false, false
local getting = "" -- the id of the wrap that is being downloaded
local painting: { stop: number, name: string, car: string, model: string }? = nil
local packing = false
local due: { at: number, order: string }? = nil -- when Vice Wraps is still busy
local status, status_bad = "", false
local sure, sure_until = "", 0.0
local mouse: any = nil
local last_press: number? = nil
local drag: { x: number, y: number }? = nil
local hover = ""
local px, py, K, screen_w, screen_h = 0.0, 60.0, 1.0, 1920, 1080
local pointer_x, pointer_y = 0.0, 0.0
local placed = false
local look = { look = 1, hue = 335, gray = false, size = 100, solid = 96 } -- the same as in the Decals menu
local keys: { [string]: string } = {} -- what opens the other two menus
local here = { car = "", name = "", list = {} :: { any }, at = -10.0 } -- the car you are in, from Vice Wraps
local ask_at = -10.0
do
    local kept: any = vise.storage.get("place")
    if type(kept) == "table" and type(kept.x) == "number" and type(kept.y) == "number" and kept.x == kept.x and kept.y == kept.y then
        px, py, placed = kept.x, kept.y, true -- a part of the screen's width, and of 1080
    end
end
local spot_x, spot_y = px, py

local function say(text: string, bad: boolean?)
    status, status_bad = text, bad == true
end
local function order(what: string)
    vise.events.emit("vwextras:order", what)
end
local function key_that_opens(): string -- never one that opens another menu
    for _, k in ipairs({ OPEN_KEY, "DELETE", "PAGEUP", "PAGEDOWN" }) do
        if k ~= keys.stickers and k ~= keys.tints then
            return k
        end
    end
    return OPEN_KEY
end
local function model_here(): string
    return if clock - here.at < 3 and #here.car > 35 then string.sub(here.car, 36) else ""
end

-- ---- what the plugin answers ----
vise.events.on("vwextras:reply", function(p: any)
    if type(p) ~= "table" then
        return
    end
    if p.kind == "wrap" and type(p.i) == "number" then
        local w: Wrap = { id = p.id, car = p.car, model = p.model, name = p.name, by = p.by, decals = p.decals, have = p.have == true }
        if loading then
            if p.i == 1 then
                coming = {}
            end
            coming[p.i] = w
        elseif wraps[p.i] and wraps[p.i].id == w.id then
            wraps[p.i] = w
        end
    elseif p.kind == "decal" and type(p.pack) == "number" then
        local k = if packs_loading then coming_packs[p.pack] else packs[p.pack]
        if not k and packs_loading then
            k = { name = "", by = "", count = 0, have = 0, d = {} }
            coming_packs[p.pack] = k
        end
        if k then
            k.d[p.i] = { name = p.name, pic = p.pic, ratio = p.ratio, have = p.have == true }
        end
    elseif p.kind == "pack" then
        local k = if packs_loading then coming_packs[p.i] else packs[p.i]
        if k then
            k.name, k.by, k.count, k.have = p.name, p.by, p.count, p.have
        end
        if packs_loading and p.i >= p.n then
            packs, coming_packs, packs_loading = coming_packs, {}, false
            open_pack = if packs[open_pack] then open_pack else 0
        end
    elseif p.kind == "pic" then
        pics[p.id] = p.pic
    elseif p.kind == "said" then
        if p.what == "list" then
            loading = false
            if p.ok then
                wraps, coming, listed = if p.n > 0 then coming else {}, {}, ""
            else
                listed = p.text
            end
        elseif p.what == "get" then
            getting = ""
            if not p.ok then
                say(p.text, true)
            elseif p.stamp == "" then
                say(p.text .. ". Open Vice Wraps.exe once to paint it")
            else -- Vice Wraps paints it as if it had just been changed, and puts it on when it is for this car
                painting = { stop = clock + 180, name = p.text, car = p.car, model = p.model }
                say("Painting it. This takes a few seconds")
                if p.model == model_here() then
                    vise.events.emit("vicewraps:expect", {})
                end
                due = { at = clock, order = "paint " .. p.wrap .. " " .. p.stamp }
            end
        else
            packing = if p.what == "share" then false else packing
            say(p.text, not p.ok)
        end
    end
end)
vise.events.on("vicewraps:painted", function(p: any)
    local one = painting
    if not one or due or type(p) ~= "table" then
        return
    end
    if p.ok == true then
        painting = nil
        say(if one.model == model_here() then "Done. Putting it on your car" else "It's ready. Get in the " .. one.car .. " and open Wraps")
    elseif string.find(tostring(p.text), "still busy", 1, true) and clock < one.stop then
        due = { at = clock + 1, order = (one :: any).order }
    else
        painting = nil
        say(tostring(p.text), true)
    end
end)
vise.events.on("vicewraps:state", function(p: any)
    if type(p) == "table" and type(p.car) == "string" and type(p.list) == "table" then
        if p.car ~= here.car then
            from.wraps, from.mine = 0, 0
        end
        here = { car = p.car, name = tostring(p.name), list = p.list, at = clock }
    end
end)
vise.events.on("carmenus:look", function(p: any)
    if type(p) ~= "table" or (p.from ~= "stickers" and p.from ~= "tints") then
        return
    end
    if type(p.key) == "string" then
        keys[p.from] = p.key
    end
    if p.from == "stickers" and type(p.look) == "number" and p.look >= 1 and p.look <= 3 and type(p.hue) == "number" and type(p.size) == "number" and type(p.solid) == "number" then
        look = { look = p.look, hue = p.hue, gray = p.gray == true, size = math.clamp(p.size, 80, 160), solid = math.clamp(p.solid, 40, 100) }
    end
end)
vise.events.on("wtints:reply", function(p: any)
    if visible and type(p) == "table" and p.kind == "mouse" then
        mouse = p
    elseif visible and type(p) == "table" and p.kind == "nomouse" then
        say("The mouse can't be used with this runner", true)
    end
end)
local function ask_looks() -- each of the two menus answers when the other one asks
    vise.events.emit("carmenus:look", { from = "tints", ask = true })
    vise.events.emit("carmenus:look", { from = "stickers", ask = true })
end

-- ---- lists ----
local function shown_wraps(): { Wrap }
    local model = model_here()
    if not mine_only or model == "" then
        return wraps
    end
    local out = {}
    for _, w in ipairs(wraps) do
        if w.model == model then
            table.insert(out, w)
        end
    end
    return out
end
local function list_now(): (string, number, number) -- which one, how many, how many at once
    if page == 1 then
        return if sharing then "mine" else "wraps", if sharing then #here.list else #shown_wraps(), ROWS
    elseif open_pack > 0 then
        return "decals", #packs[open_pack].d, CELLS
    end
    return "packs", #packs, PACKS
end
local function load_community()
    if not loading then
        loading, listed, asked_pic = true, nil, {}
        order("community")
    end
end
local function load_packs()
    if not packs_loading then
        packs_loading, coming_packs = true, {}
        order("packs")
    end
end

-- ---- where everything is ----
type Box = { id: string, x: number, y: number, w: number, h: number }
local function boxes(): ({ Box }, number) -- what can be clicked, and how long the page is
    local out: { Box } = {}
    local function add(id: string, x: number, y: number, w: number, h: number)
        table.insert(out, { id = id, x = x, y = y, w = w, h = h })
    end
    add("page1", 16, HEAD + 2, (W - 32) / 2, 40)
    add("page2", 16 + (W - 32) / 2, HEAD + 2, (W - 32) / 2, 40)
    add("close", W - 46, 13, 30, 30)
    local y = HEAD + 50
    local which, n, most = list_now()
    local first = from[which]
    if page == 1 then
        if sharing then
            add("back", 16, y, 100, 34)
        else
            add("this", 16, y, 150, 34)
            add("all", 172, y, 120, 34)
            add("again", W - 50, y, 34, 34)
        end
        y += 44
        for r = 1, ROWS do
            if first + r <= n then
                add("row" .. r, 26, y + 8 + (r - 1) * 75, W - 52, 69)
            end
        end
        y += 14 + ROWS * 75
    elseif open_pack > 0 then
        add("back", 16, y, 34, 34)
        add("every", W - 156, y, 140, 34)
        y += 44
        for r = 1, CELLS do
            if first + r <= n then
                add("row" .. r, 26 + (r - 1) % 2 * 248, y + 8 + (r - 1) // 2 * 97, 240, 90)
            end
        end
        y += 14 + CELLS / 2 * 97
    else
        for r = 1, PACKS do
            if first + r <= n then
                add("row" .. r, 26, y + 8 + (r - 1) * 72, W - 52, 66)
            end
        end
        y += 14 + PACKS * 72
    end
    if n > most then
        add("less", 26, y + 6, 28, 26)
        add("more", W - 54, y + 6, 28, 26)
    end
    y += 38
    if page == 1 and not sharing then
        add("share", 16, y, W - 32, 42)
        y += 50
    end
    return out, y
end
local function height(): number
    local _, h = boxes()
    return h + 50
end
local function fit_screen()
    local vw, vh = vise.ui.viewport_size()
    screen_w, screen_h = if vw > 0 then vw else 1920, if vh > 0 then vh else 1080
    K = look.size / 100 * math.clamp(screen_h / 1080, 0.7, 3)
    K = math.min(K, screen_h / 700, screen_w / W)
    px = math.clamp(px, 0, math.max(0, screen_w - W * K))
    py = math.clamp(py, 0, math.max(0, screen_h - height() * K))
end
local switching = false
local function set_open(open: boolean)
    visible, mouse, last_press, drag, hover, sure = open, nil, nil, nil, "", ""
    lease, opened = clock, clock
    if open then
        switching = true -- the other two close: each does when it thinks the other one opens
        vise.events.emit("carmenus:open", "tints")
        vise.events.emit("carmenus:open", "stickers")
        switching = false
        ask_looks()
        fit_screen()
        px = if placed then spot_x * screen_w else screen_w - W * K - 60 * K
        py = spot_y / 1080 * screen_h
        fit_screen()
        ask_at = -10
        load_packs()
        if page == 1 and listed ~= "" then
            load_community()
        end
        say("")
    end
    vise.events.emit("wtints:request", if open then "open" else "close")
end
vise.events.on("carmenus:open", function(who: any)
    if visible and not switching and clock - opened > 0.2 and (who == "stickers" or who == "tints") then
        set_open(false)
    end
end)

local function press(id: string)
    local asked = sure == id and clock < sure_until
    sure = ""
    local which, n, most = list_now()
    local r = tonumber(string.match(id, "^row(%d)$"))
    if id == "close" then
        set_open(false)
    elseif id == "page1" or id == "page2" then
        page, sharing = if id == "page1" then 1 else 2, false
        say("")
        if page == 1 and listed == nil then
            load_community()
        end
    elseif id == "less" then
        from[which] = math.max(0, from[which] - most)
    elseif id == "more" then
        from[which] = if from[which] + most < n then from[which] + most else from[which]
    elseif id == "back" then
        sharing, open_pack = false, 0
        say("")
    elseif id == "this" or id == "all" then
        mine_only, from.wraps = id == "this", 0
    elseif id == "again" then
        load_community()
    elseif id == "share" then
        if listed ~= "" then
            say(if loading then "One moment, still loading" else listed or "The list isn't loaded", true)
        elseif model_here() == "" then
            say("Get in the car that wears it first", true)
        elseif #here.list == 0 then
            say("You have no wraps for this car yet", true)
        else
            sharing, from.mine = true, 0
            say("Click the wrap you want to share")
        end
    elseif id == "every" then
        local k = packs[open_pack]
        if k.have >= #k.d and not asked then
            sure, sure_until = id, clock + 4
        else
            order((if k.have < #k.d then "add " else "take ") .. open_pack .. " 0")
        end
    elseif r and page == 1 and sharing then
        local one = here.list[from.mine + r]
        if one and not packing then
            packing = true
            say("Packing " .. tostring(one.name))
            order("share " .. tostring(one.id))
        end
    elseif r and page == 1 then
        local w = shown_wraps()[from.wraps + r]
        if w and w.have then
            say(if w.model == model_here() then "You have it. It's on the Wraps page of your Decals menu" else "You have it. Get in the " .. w.car .. " to wear it")
        elseif w and getting == "" and not painting then
            getting = w.id
            say("Downloading " .. w.name)
            order("get " .. w.id)
        end
    elseif r and open_pack > 0 then
        local d = packs[open_pack].d[from.decals + r]
        if d then
            order((if d.have then "take " else "add ") .. open_pack .. " " .. (from.decals + r))
        end
    elseif r then
        open_pack, from.decals = from.packs + r, 0
        say("Click a decal to add it. Click again to remove it")
    end
end
local function run_mouse()
    local m = mouse
    if not m or m.usable ~= true then
        hover, drag = "", nil
        return
    end
    local sx, sy = if m.w > 0 then screen_w / m.w else 1, if m.h > 0 then screen_h / m.h else 1
    pointer_x, pointer_y = m.x * sx, m.y * sy
    local function at(x: number, y: number): string
        for _, b in ipairs((boxes())) do
            if x >= b.x and x < b.x + b.w and y >= b.y and y < b.y + b.h then
                return b.id
            end
        end
        return if x >= 0 and x < W and y >= 0 and y < HEAD then "title" else ""
    end
    if last_press == nil then
        last_press = m.press
    elseif m.press ~= last_press then
        last_press = m.press
        local cx, cy = m.px * sx, m.py * sy
        local id = at((cx - px) / K, (cy - py) / K)
        if id == "title" then
            drag = { x = cx - px, y = cy - py }
        elseif id ~= "" then
            press(id)
            if not visible then
                return
            end
        end
    end
    if drag and m.down then
        px, py = pointer_x - drag.x, pointer_y - drag.y
    elseif drag then
        drag, placed = nil, true
        spot_x, spot_y = px / screen_w, py / screen_h * 1080
        vise.storage.set("place", { x = spot_x, y = spot_y })
    end
    fit_screen()
    hover = at((pointer_x - px) / K, (pointer_y - py) / K)
end

local told = false
vise.on_tick(function(dt: number)
    clock += math.clamp(dt, 0, 0.25)
    if not told and clock > 1 then
        told = true
        ask_looks()
    end
    if vise.input.just_pressed(key_that_opens()) then
        set_open(not visible)
    end
    local one = due
    if one and clock >= one.at then
        due = nil
        if painting then
            (painting :: any).order = one.order
        end
        vise.events.emit("vicewraps:order", one.order)
    end
    if painting and clock > painting.stop then
        painting = nil
        say("Vice Wraps didn't answer. Open Vice Wraps.exe once instead", true)
    end
    if visible then
        if clock - lease >= 0.25 then
            lease = clock
            vise.events.emit("wtints:request", "open")
        end
        if clock - ask_at >= 0.5 then
            ask_at = clock
            vise.events.emit("vicewraps:ask", {})
        end
        run_mouse()
        if visible and page == 1 and not sharing then -- pictures only of what is on the screen
            local list = shown_wraps()
            for i = from.wraps + 1, math.min(#list, from.wraps + ROWS) do
                if not asked_pic[list[i].id] and not loading then
                    asked_pic[list[i].id] = true
                    order("pic " .. list[i].id)
                end
            end
        end
    end
end)
vise.on_unload(function()
    if visible then
        pcall(vise.events.emit, "wtints:request", "close")
    end
end)

-- ---- drawing ----
local PAINTS = { -- the looks of the Decals menu: Slate, Black and Light
    { back = { 0.070, 0.086, 0.114 }, card = { 0.105, 0.127, 0.165 }, button = { 0.170, 0.204, 0.259 }, hot = 0.07, text = { 0.94, 0.96, 0.98 }, quiet = { 0.60, 0.66, 0.74 }, edge = { 0.20, 0.24, 0.30 } },
    { back = { 0.020, 0.020, 0.024 }, card = { 0.065, 0.065, 0.072 }, button = { 0.140, 0.140, 0.152 }, hot = 0.08, text = { 0.96, 0.96, 0.97 }, quiet = { 0.62, 0.62, 0.65 }, edge = { 0.17, 0.17, 0.19 } },
    { back = { 0.900, 0.912, 0.930 }, card = { 0.985, 0.988, 0.993 }, button = { 0.835, 0.856, 0.888 }, hot = -0.07, text = { 0.09, 0.11, 0.15 }, quiet = { 0.36, 0.40, 0.47 }, edge = { 0.76, 0.79, 0.83 } },
}
local function color(hue: number, gray: boolean): Paint
    if gray then
        return if look.look == 3 then { 0.30, 0.34, 0.41 } else { 0.90, 0.92, 0.95 }
    end
    local out = {}
    for i, turn in ipairs({ 0, 240, 120 }) do
        local h = math.abs((hue + turn) % 360 / 60 - 3) - 1
        out[i] = (1 - 0.74 * (1 - math.clamp(h, 0, 1))) * (if look.look == 3 then 0.80 else 0.98)
    end
    return out
end
local LETTERS = type((vise.ui :: any).draw_text_px) == "function" and type((vise.ui :: any).measure_text_px) == "function"
local cut: { [string]: string }, cuts = {}, 0
local lost: { [string]: number } = {} -- pictures that couldn't be drawn, and how often
local function picture(file: string, x: number, y: number, w: number, h: number, c: Paint, a: number): boolean
    if (lost[file] or 0) >= 90 or type((vise.ui :: any).draw_image) ~= "function" then
        return false
    end
    local ok, drawn = pcall(vise.ui.draw_image, "vice_extras/" .. file, math.floor(x + 0.5), math.floor(y + 0.5), math.floor(w + 0.5), math.floor(h + 0.5), c[1], c[2], c[3], a)
    lost[file] = if ok and drawn then 0 else (lost[file] or 0) + 1
    return ok and drawn == true
end
local WHITE: Paint = { 1, 1, 1 }
-- "EXTRAS" in arcade letters (Press Start 2P, OFL): left, top and width of each row, in squares.
local WORD = { w = 47, { 0, 0, 7, 1 }, { 0, 1, 2, 2 }, { 0, 3, 6, 1 }, { 0, 4, 2, 2 }, { 0, 6, 7, 1 }, { 8, 0, 2, 2 }, { 8, 5, 2, 2 }, { 9, 2, 2, 1 }, { 9, 4, 2, 1 }, { 10, 3, 3, 1 }, { 12, 2, 2, 1 }, { 12, 4, 2, 1 }, { 13, 0, 2, 2 }, { 13, 5, 2, 2 }, { 17, 0, 6, 1 }, { 19, 1, 2, 6 }, { 24, 0, 6, 1 }, { 24, 1, 2, 3 }, { 24, 4, 5, 1 }, { 24, 5, 2, 2 }, { 27, 5, 3, 1 }, { 28, 3, 3, 1 }, { 28, 6, 3, 1 }, { 29, 1, 2, 2 }, { 32, 2, 2, 2 }, { 32, 4, 7, 1 }, { 32, 5, 2, 2 }, { 33, 1, 2, 1 }, { 34, 0, 3, 1 }, { 36, 1, 2, 1 }, { 37, 2, 2, 2 }, { 37, 5, 2, 2 }, { 40, 1, 2, 2 }, { 40, 5, 2, 1 }, { 41, 0, 5, 1 }, { 41, 3, 5, 1 }, { 41, 6, 5, 1 }, { 45, 1, 2, 1 }, { 45, 4, 2, 2 } }

vise.ui.on_hud(function()
    if not visible then
        return
    end
    local ui: any = vise.ui
    local paint = PAINTS[look.look]
    local main = color(look.hue, look.gray)
    local second: Paint = if look.gray then main else color(look.hue + 45, false)
    local on_main: Paint = if 0.30 * main[1] + 0.59 * main[2] + 0.11 * main[3] > 0.56 then { 0.04, 0.05, 0.07 } else WHITE
    local show = math.clamp((clock - opened) / 0.12, 0.15, 1)
    local good: Paint = if look.look == 3 then { 0.05, 0.52, 0.28 } else { 0.36, 0.86, 0.55 }
    local red: Paint = if look.look == 3 then { 0.78, 0.16, 0.18 } else { 1, 0.45, 0.41 }
    local function rect(x: number, y: number, w: number, h: number, c: Paint, round: number?, a: number?)
        ui.draw_rect(px + x * K, py + y * K, w * K, h * K, c[1], c[2], c[3], (a or 1) * show, (round or 0) * K)
    end
    local function ring(x: number, y: number, w: number, h: number, c: Paint, round: number, thick: number)
        if type(ui.draw_rect_outline) == "function" then
            ui.draw_rect_outline(px + x * K, py + y * K, w * K, h * K, c[1], c[2], c[3], show, round * K, math.max(1, thick * K))
        end
    end
    local function line(x1: number, y1: number, x2: number, y2: number, c: Paint, thick: number, a: number?)
        ui.draw_line(px + x1 * K, py + y1 * K, px + x2 * K, py + y2 * K, c[1], c[2], c[3], (a or 1) * show, thick * K)
    end
    local function width(text: string, size: number, weight: number): number
        local ok, w = pcall(if LETTERS then ui.measure_text_px else ui.measure_text, text, if LETTERS then size * K else nil, if LETTERS then weight else nil)
        return if ok and type(w) == "number" and w > 0 then w / K else #text * size * 0.5
    end
    -- y: the middle of the line. how: 0 starts at x, 1 has its middle there, 2 ends there. room: the most it may take.
    local function text(x: number, y: number, words: string, size: number, c: Paint, weight: number, how: number, room: number?, a: number?)
        if room then
            local key = words .. "|" .. size .. "|" .. math.floor(room) .. "|" .. math.floor(K * 100)
            local short = cut[key]
            if not short then
                short = words
                while #short > 1 and width(if short == words then words else short .. "...", size, weight) > room do
                    short = string.gsub(string.gsub(short, "[^\128-\191][\128-\191]*$", ""), " +$", "")
                end
                short = if short == words then words else short .. "..."
                cut[key] = short
                cuts += 1
            end
            words = short
        end
        if LETTERS then
            ui.draw_text_px(px + x * K, py + (y - size * 0.5) * K, words, size * K, c[1], c[2], c[3], (a or 1) * show, weight, how)
        else
            ui.draw_text(px + (x - width(words, size, weight) * how / 2) * K, py + y * K - 8, words, c[1], c[2], c[3], (a or 1) * show)
        end
    end
    local function icon(name: string, x: number, y: number, size: number, c: Paint, a: number?)
        size = math.floor(size * K + 0.5)
        local file = "icons/" .. name .. "_" .. (if size <= 26 then 24 elseif size <= 40 then 36 else 72) .. ".png"
        picture(file, px + x * K - size / 2, py + y * K - size / 2, size, size, c, (a or 1) * show)
    end
    local function lit(c: Paint, hot: boolean): Paint
        local by = if hot then paint.hot else 0
        return { c[1] + by, c[2] + by, c[3] + by }
    end
    -- a picture with its own shape, in the middle of a place
    local function fitted(file: string, ratio: number, x: number, y: number, w: number, h: number, a: number?): boolean
        local fw = math.min(w, h * ratio)
        return picture(file, px + (x + (w - fw) / 2) * K, py + (y + (h - fw / ratio) / 2) * K, fw * K, fw / ratio * K, WHITE, (a or 1) * show)
    end
    if cuts > 300 then
        cuts, cut = 0, {}
    end

    local all, bottom = boxes()
    local h = bottom + 50
    local at: { [string]: Box } = {}
    for _, b in ipairs(all) do
        at[b.id] = b
    end
    for i = 1, 3 do -- a soft shadow
        rect(-i * 3, -i * 3 + 4, W + i * 6, h + i * 6, { 0, 0, 0 }, 14 + i * 3, 0.10)
    end
    rect(0, 0, W, h, paint.back, 18, look.solid / 100)
    ring(0, 0, W, h, paint.edge, 18, 1)

    -- top: the logo, the name, and the cross
    UI.logo(math.floor(px + 18 * K + 0.5), math.floor(py + 13 * K + 0.5), math.max(1, math.floor(3 * K + 0.25)), if look.look == 3 then 0.88 else 1, show)
    local c = math.max(1, math.floor(2 * K + 0.5))
    local left, top = math.floor(px + W / 2 * K - WORD.w * c / 2 + 0.5), math.floor(py + 11 * K + 0.5)
    for pass = 1, 2 do
        for _, b in ipairs(WORD) do
            local t = b[1] / WORD.w
            local p: Paint = if pass == 1 then { 0.48, 0.17, 0.84 } else UI.mix({ 1, 0.18, 0.58 }, { 1, 0.80, 0.34 }, t)
            local o = if pass == 1 then (c + 1) // 2 else 0
            ui.draw_rect(left + b[1] * c + o, top + b[2] * c + o, b[3] * c, b[4] * c, p[1], p[2], p[3], show, 0)
        end
    end
    text(W / 2, 41, VERSION .. "   for Vice Wraps", 12, paint.quiet, 0, 1)
    rect(W - 46, 13, 30, 30, if hover == "close" then { 0.86, 0.24, 0.26 } else paint.card, 10)
    icon("x", W - 31, 28, 17, if hover == "close" then WHITE else paint.quiet)

    -- the two pages
    local groove: Paint = if look.look == 3 then paint.button else UI.mix(paint.back, { 0, 0, 0 }, 0.35)
    rect(16, HEAD + 2, W - 32, 40, groove, 13)
    for i, one in ipairs({ { "Community", "users" }, { "Decal Packs", "package" } }) do
        local b, on = at["page" .. i], page == i
        if on then
            UI.glow(px + (b.x + 4) * K, py + (b.y + 4) * K, (b.w - 8) * K, 32 * K, 10 * K, main, show, K)
            UI.pill(px + (b.x + 4) * K, py + (b.y + 4) * K, (b.w - 8) * K, 32 * K, 10 * K, main, second, show)
        elseif hover == "page" .. i then
            rect(b.x + 4, b.y + 4, b.w - 8, 32, paint.button, 10)
        end
        local ink = if on then on_main elseif hover == "page" .. i then paint.text else paint.quiet
        local w = width(one[1], 15, 2)
        icon(one[2], b.x + b.w / 2 - w / 2 - 6, b.y + 20, 18, ink)
        text(b.x + b.w / 2 + 12, b.y + 20, one[1], 15, ink, 2, 1)
    end

    local function button(id: string, words: string, name: string, on: boolean, danger: boolean?)
        local b = at[id]
        local hot = hover == id
        rect(b.x, b.y, b.w, b.h, if danger then { 0.80, 0.22, 0.25 } elseif on then UI.mix(paint.card, main, 0.40) else lit(paint.button, hot), 10)
        if on then
            ring(b.x, b.y, b.w, b.h, main, 10, 1.5)
        end
        local ink = if danger then WHITE else paint.text
        if words == "" then
            icon(name, b.x + b.w / 2, b.y + b.h / 2, 17, ink)
        else
            local w = math.min(width(words, 14, 1), b.w - 44)
            icon(name, b.x + b.w / 2 - w / 2 - 5, b.y + b.h / 2, 16, ink)
            text(b.x + b.w / 2 + 11, b.y + b.h / 2, words, 14, ink, 1, 1, b.w - 40)
        end
    end
    local function nothing(name: string, title: string, words: string, more: string?) -- in place of a list
        local y = HEAD + 50 + 44 + 110
        icon(name, W / 2, y, 54, paint.quiet, 0.55)
        text(W / 2, y + 56, title, 16.5, paint.text, 1, 1, W - 70)
        text(W / 2, y + 82, words, 13.5, paint.quiet, 0, 1, W - 60)
        if more then
            text(W / 2, y + 101, more, 13.5, paint.quiet, 0, 1, W - 60)
        end
    end
    local which, n, most = list_now()
    local first = from[which]
    local y = HEAD + 50
    if page == 1 then
        local model = model_here()
        if sharing then
            button("back", "Back", "arrow-left", false)
            text(128, y + 17, "Your wraps for the " .. (if here.name ~= "" then here.name else "car"), 14.5, paint.text, 1, 0, W - 150)
        else
            button("this", if model ~= "" and here.name ~= "" then here.name else "This Car", "car", mine_only and model ~= "")
            button("all", "All Cars", "layout-grid", not mine_only or model == "")
            button("again", "", "refresh-cw", loading)
        end
        rect(16, y + 44, W - 32, ROWS * 75 + 8, paint.card, 13)
        if sharing and n == 0 then
            nothing("car", "No wraps for this car", "Make one first, then share it.")
        elseif not sharing and n == 0 then
            if loading then
                nothing("refresh-cw", "Loading", "Getting the list from GitHub.")
            elseif listed and listed ~= "" then
                nothing("wifi-off", listed, "Your decal packs work without it.")
            elseif #wraps == 0 then
                nothing("users", "Nothing here yet", "Be the first: share one of yours below.")
            else
                nothing("car", "None for this car yet", "Click All Cars to see the others,", "or share yours below.")
            end
        end
        local list: { any } = if sharing then here.list else shown_wraps()
        for r = 1, math.min(ROWS, n - first) do
            local one, b = list[first + r], at["row" .. r]
            if one and b then
                local hot, busy = hover == b.id, not sharing and getting == one.id
                rect(b.x, b.y, b.w, b.h, UI.mix(paint.card, paint.button, if hot then 0.9 else 0.45), 11)
                if busy then
                    ring(b.x, b.y, b.w, b.h, main, 11, 1.5)
                end
                local file = if sharing then "../vice_wraps/wrap_" .. tostring(one.id) .. ".png" else pics[one.id]
                rect(b.x + 8, b.y + 7, 122, 55, UI.mix(paint.card, { 0, 0, 0 }, if look.look == 3 then 0.12 else 0.25), 8)
                local drawn = false
                if sharing then
                    local ok, d = pcall(ui.draw_image, "vice_wraps/wrap_" .. tostring(one.id) .. ".png", math.floor(px + (b.x + 10) * K), math.floor(py + (b.y + 8.5) * K), math.floor(118 * K), math.floor(52 * K), 1, 1, 1, show)
                    drawn = ok and d == true
                elseif file and file ~= "" then
                    drawn = fitted("cache/" .. file, 118 / 52, b.x + 10, b.y + 8.5, 118, 52)
                end
                if not drawn then
                    icon("car", b.x + 69, b.y + 34, 28, paint.quiet, 0.5)
                end
                local room = b.w - 260
                text(b.x + 144, b.y + 25, one.name, 15, paint.text, 1, 0, room)
                local count = if one.decals == 1 then "1 decal" else tostring(one.decals) .. " decals"
                text(b.x + 144, b.y + 47, if sharing then count else "by " .. one.by .. (if mine_only and model ~= "" then ", " .. count else ", " .. one.car), 12.5, paint.quiet, 0, 0, room)
                local have = not sharing and one.have
                local words = if sharing then "Share" elseif busy then "Getting" elseif have then "Got it" else "Get"
                if have then
                    icon("check", b.x + b.w - 78, b.y + 34.5, 16, good)
                    text(b.x + b.w - 64, b.y + 34.5, words, 13.5, good, 1, 0)
                else
                    rect(b.x + b.w - 100, b.y + 19, 88, 31, if hot then main else UI.mix(paint.card, main, 0.34), 9)
                    icon(if sharing then "share-2" else "download", b.x + b.w - 81, b.y + 34.5, 15, if hot then on_main else paint.text)
                    text(b.x + b.w - 46, b.y + 34.5, words, 13.5, if hot then on_main else paint.text, 1, 1)
                end
            end
        end
    elseif open_pack > 0 then
        local k = packs[open_pack]
        button("back", "", "arrow-left", false)
        text(62, y + 11, k.name, 15.5, paint.text, 2, 0, W - 240)
        text(62, y + 29, #k.d .. " decals" .. (if k.by ~= "" then " by " .. k.by else ""), 12.5, paint.quiet, 0, 0, W - 240)
        local full = k.have >= #k.d
        local ask = sure == "every" and clock < sure_until
        button("every", if ask then "Sure?" elseif full then "Remove All" else "Add All", if full then "trash-2" else "plus", not full, ask)
        rect(16, y + 44, W - 32, CELLS / 2 * 97 + 8, paint.card, 13)
        for r = 1, math.min(CELLS, n - first) do
            local d, b = k.d[first + r], at["row" .. r]
            if d and b then
                local hot = hover == b.id
                rect(b.x, b.y, b.w, b.h, UI.mix(paint.card, paint.button, if hot then 0.9 else 0.45), 11)
                rect(b.x + 6, b.y + 6, b.w - 12, 57, { 0.40, 0.44, 0.50 }, 7)
                if not fitted("cache/" .. d.pic, math.max(d.ratio, 0.05), b.x + 14, b.y + 9, b.w - 28, 51) then
                    icon("package", b.x + b.w / 2, b.y + 34, 24, paint.quiet, 0.5)
                end
                if d.have then
                    ring(b.x, b.y, b.w, b.h, good, 11, 1.5)
                end
                text(b.x + 12, b.y + 76, d.name, 13.5, paint.text, 0, 0, b.w - 50)
                icon(if d.have then (if hot then "trash-2" else "check") else "plus", b.x + b.w - 17, b.y + 76, 16, if d.have then (if hot then red else good) elseif hot then main else paint.quiet)
            end
        end
    else
        rect(16, y, W - 32, PACKS * 72 + 8, paint.card, 13)
        if n == 0 then
            nothing("package", if packs_loading then "Getting your packs ready" else "No decal packs", if packs_loading then "The first time takes a moment." else "Put them in the Decal Packs folder,", if packs_loading then nil else "next to My Decals.")
        end
        for r = 1, math.min(PACKS, n - first) do
            local k, b = packs[first + r], at["row" .. r]
            if k and b then
                local hot = hover == b.id
                rect(b.x, b.y, b.w, b.h, UI.mix(paint.card, paint.button, if hot then 0.9 else 0.45), 11)
                for i = 1, math.min(3, #k.d) do
                    rect(b.x + 8 + (i - 1) * 78, b.y + 8, 73, 50, { 0.40, 0.44, 0.50 }, 7)
                    fitted("cache/" .. k.d[i].pic, math.max(k.d[i].ratio, 0.05), b.x + 12 + (i - 1) * 78, b.y + 11, 65, 44)
                end
                text(b.x + 252, b.y + 24, k.name, 15, paint.text, 1, 0, b.w - 290)
                text(b.x + 252, b.y + 45, if k.have == 0 then #k.d .. " decals" elseif k.have >= #k.d then "All " .. #k.d .. " added" else k.have .. " of " .. #k.d .. " added", 12.5, if k.have > 0 then good else paint.quiet, 0, 0, b.w - 290)
                line(b.x + b.w - 20, b.y + 27, b.x + b.w - 14, b.y + 33, if hot then main else paint.quiet, 2)
                line(b.x + b.w - 14, b.y + 33, b.x + b.w - 20, b.y + 39, if hot then main else paint.quiet, 2)
            end
        end
    end
    local less, more = at.less, at.more
    if less and more then
        for _, b in ipairs({ less, more }) do
            local works = if b.id == "less" then first > 0 else first + most < n
            local d = if b.id == "less" then 1 else -1
            local cx, cy, a = b.x + b.w / 2, b.y + b.h / 2, if works then 1 else 0.4
            local ink = if works and hover == b.id then main else paint.text
            rect(b.x, b.y, b.w, b.h, lit(paint.button, works and hover == b.id), 9, a)
            line(cx + 2.5 * d, cy - 5, cx - 2.5 * d, cy, ink, 2, a)
            line(cx - 2.5 * d, cy, cx + 2.5 * d, cy + 5, ink, 2, a)
        end
        text(W / 2, less.y + 13, (first + 1) .. " to " .. math.min(n, first + most) .. " of " .. n, 14, paint.quiet, 0, 1)
    end
    if at.share then
        button("share", "Share My Wrap", "share-2", false)
    end

    -- bottom: what just happened, and how it works
    local dot = if status_bad then red else main
    rect(18, bottom + 7, 11, 11, dot, 5.5, 0.25)
    rect(20, bottom + 9, 7, 7, dot, 3.5)
    text(34, bottom + 12.5, if status ~= "" then status elseif page == 1 then "Wraps other players shared" else "Pick a pack", 14, paint.text, 0, 0, W - 54)
    text(20, bottom + 33, if page == 1 then "Made by players. Not checked by Rockstar or VISE" elseif open_pack > 0 then "Then: Decals menu, Add Decal" else "Your own pack: a folder of pictures in Decal Packs", 12.5, paint.quiet, 0, 0, W - 40)

    local m = mouse
    if m and m.usable == true and m.look ~= true then
        local z = math.max(1, K)
        for i = 0, math.floor(16 * z) do
            local w = math.min(i / z, 11) * 0.8 * z
            ui.draw_line(pointer_x - 1, pointer_y + i, pointer_x + w + 2, pointer_y + i, 0, 0, 0, 1)
        end
        for i = math.floor(2 * z), math.floor(14 * z) do
            local w = math.min(i / z, 11) * 0.8 * z
            ui.draw_line(pointer_x + 0.5, pointer_y + i, pointer_x + w - 0.5, pointer_y + i, 1, 1, 1, 1)
        end
    end
end)
