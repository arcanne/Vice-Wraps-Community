// Vice Wraps Extras: decal packs and the community's wraps, for Vice Wraps (VISE, offline story mode).
// Files only: nothing here touches the game itself. The menu is scripts/vice_wraps_extras.luau.
// Decal packs: "Decal Packs\<pack>\*.png". Adding a decal copies it into "My Decals", where Vice Wraps finds it.
// Community: a list and files on GitHub (scripts\vice_extras\community.txt says where). It is only asked when the page is opened.
#include <vise.hpp>
#define NOMINMAX
#include <windows.h>
#include <winhttp.h>
#include <bcrypt.h>
#include <shellapi.h>
#include <objbase.h>
#include <gdiplus.h>
#include <algorithm>
#include <atomic>
#include <condition_variable>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <deque>
#include <filesystem>
#include <fstream>
#include <memory>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

namespace {
namespace fs = std::filesystem;
using std::string; using std::wstring; using Bytes = std::vector<uint8_t>;
const vise_host_api_v1* host = nullptr;
fs::path home;  // the folder that has plugins, scripts and My Decals

// ---- words ----
string narrow(const wstring& w) { string o((size_t)WideCharToMultiByte(CP_UTF8, 0, w.data(), (int)w.size(), nullptr, 0, nullptr, nullptr), 0); WideCharToMultiByte(CP_UTF8, 0, w.data(), (int)w.size(), o.data(), (int)o.size(), nullptr, nullptr); return o; }
wstring widen(const string& s) { wstring o((size_t)MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), nullptr, 0), 0); MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), o.data(), (int)o.size()); return o; }
wstring low(wstring s) { CharLowerBuffW(s.data(), (DWORD)s.size()); return s; }  // the way Vice Wraps does it: ids are made of it
bool only(const string& s, const char* these) { return !s.empty() && s.find_first_not_of(these) == string::npos; }
wstring clean(const wstring& s, size_t most = 60) {  // only what a file name can have, as Vice Wraps does it
    wstring o; for (wchar_t c : s) if (c >= 32 && !wcschr(L"<>:\"/\\|?*", c) && o.size() < most) o += c;
    while (!o.empty() && (o.back() == L' ' || o.back() == L'.')) o.pop_back();
    while (!o.empty() && o[0] == L' ') o.erase(0, 1);
    for (auto n : {L"con", L"prn", L"aux", L"nul"}) if (low(o) == n) o += L" decal";
    return o;
}
string quoted(const string& t) { string o; for (char c : t) { if (c == '"' || c == '\\') o += '\\'; if ((unsigned char)c >= 32) o += c; } return o; }

// ---- files ----
bool slurp(const fs::path& f, Bytes& b, size_t most = 60u << 20) {
    std::error_code e; const auto n = fs::file_size(f, e); if (e || n > most) return false;
    std::ifstream i(f, std::ios::binary); b.resize((size_t)n); return (n == 0 || i.read((char*)b.data(), (std::streamsize)n)) && i;
}
bool write_all(const fs::path& to, const Bytes& b) {  // whole or not at all
    std::error_code e; const fs::path half = fs::path(to).concat(L".tmp"); { std::ofstream o(half, std::ios::binary); o.write((const char*)b.data(), (std::streamsize)b.size()); if (!o) { o.close(); fs::remove(half, e); return false; } }
    fs::rename(half, to, e); if (e) { std::error_code e2; fs::remove(half, e2); } return !e;
}
bool same_file(const fs::path& a, const fs::path& b) { std::error_code e, e2; const auto n = fs::file_size(a, e), m = fs::file_size(b, e2); if (e || e2 || n != m) return false; Bytes x, y; return slurp(a, x) && slurp(b, y) && x == y; }
bool picture(const fs::path& f) { const wstring x = low(f.extension().wstring()); return x == L".png" || x == L".jpg" || x == L".jpeg" || x == L".bmp"; }
fs::path decals() { std::error_code e; const fs::path now = home / L"My Decals", old = home / L"My Stickers"; return !fs::exists(now, e) && fs::is_directory(old, e) ? old : now; }
fs::path extras() { return home / L"scripts" / L"vice_extras"; }
uint64_t mix(const void* p, size_t n, uint64_t h = 14695981039346656037ull) { for (size_t i = 0; i < n; ++i) h = (h ^ ((const uint8_t*)p)[i]) * 1099511628211ull; return h; }
bool png_size(const Bytes& b, uint32_t& w, uint32_t& h) { static const uint8_t M[8] = {0x89, 'P', 'N', 'G', 13, 10, 26, 10}; if (b.size() < 33 || memcmp(b.data(), M, 8) || memcmp(&b[12], "IHDR", 4)) return false; const auto q = [&](size_t i) { return (uint32_t)b[i] << 24 | b[i + 1] << 16 | b[i + 2] << 8 | b[i + 3]; }; w = q(16); h = q(20); return w && h; }

// ---- to the menu: made on the worker, sent in the game's own time ----
std::mutex out_lock; std::deque<string> out;
void tell(const string& json) { std::lock_guard<std::mutex> g(out_lock); out.push_back(json); }
string str(const char* k, const string& v) { return string(",\"") + k + "\":\"" + quoted(v) + "\""; }
string num(const char* k, long long v) { return string(",\"") + k + "\":" + std::to_string(v); }
string yes(const char* k, bool v) { return string(",\"") + k + "\":" + (v ? "true" : "false"); }
void said(const char* what, bool ok, const string& text, const string& more = "") { tell(string("{\"kind\":\"said\"") + str("what", what) + yes("ok", ok) + str("text", text) + more + "}"); }
void log(const string& t) { const string s = "vice-wraps-extras: " + t; host->log(host->ctx, VISE_LOG_INFO, {s.data(), s.size()}); }
std::atomic<bool> stop{false};

// ---- decal packs ----
struct Decal { fs::path file; string pic; double ratio = 1; }; struct Pack { fs::path at; string name, by; std::vector<Decal> d; }; std::vector<Pack> packs;  // the worker's
fs::path there(const Pack& p, const Decal& d) {  // where it is in My Decals. Empty: it isn't
    for (const fs::path& f : {decals() / d.file.filename(), decals() / (d.file.stem().wstring() + L" (" + clean(p.at.filename().wstring()) + L")" + d.file.extension().wstring())}) if (same_file(f, d.file)) return f; return {};
}
CLSID png_kind() { return {0x557cf406, 0x1a04, 0x11d3, {0x9a, 0x73, 0x00, 0x00, 0xf8, 0x1e, 0xf3, 0x2e}}; }
bool small_picture(Decal& d) {  // a small one that the menu can draw; made once
    std::error_code e, e2; const auto t = fs::last_write_time(d.file, e).time_since_epoch().count(); const auto n = fs::file_size(d.file, e2); if (e || e2) return false;
    const wstring p = d.file.wstring(); uint64_t h = mix(p.data(), p.size() * 2); h = mix(&t, sizeof t, h); h = mix(&n, sizeof n, h); char b[40]; snprintf(b, sizeof b, "d_%016llx.png", (unsigned long long)h);
    const fs::path to = extras() / L"cache" / b; Bytes f; uint32_t w = 0, q = 0; if (slurp(to, f, 4 << 20) && png_size(f, w, q)) { d.pic = b; d.ratio = (double)w / q; return true; }
    Gdiplus::Bitmap in(p.c_str()); if (in.GetLastStatus() != Gdiplus::Ok || !in.GetWidth() || !in.GetHeight() || in.GetWidth() > 8192 || in.GetHeight() > 8192) return false;
    const double k = std::min({1., 360. / in.GetWidth(), 200. / in.GetHeight()}); const int sw = std::max(1, (int)(in.GetWidth() * k)), sh = std::max(1, (int)(in.GetHeight() * k));
    Gdiplus::Bitmap o(sw, sh, PixelFormat32bppARGB); { Gdiplus::Graphics g(&o); g.Clear(Gdiplus::Color(0, 0, 0, 0)); g.SetInterpolationMode(Gdiplus::InterpolationModeHighQualityBicubic); g.SetPixelOffsetMode(Gdiplus::PixelOffsetModeHighQuality); Gdiplus::ImageAttributes a; a.SetWrapMode(Gdiplus::WrapModeTileFlipXY); g.DrawImage(&in, Gdiplus::Rect(0, 0, sw, sh), 0, 0, (int)in.GetWidth(), (int)in.GetHeight(), Gdiplus::UnitPixel, &a); }
    fs::create_directories(to.parent_path(), e); const CLSID c = png_kind(); const fs::path half = fs::path(to).concat(L".tmp"); if (o.Save(half.c_str(), &c, nullptr) != Gdiplus::Ok) return false; fs::rename(half, to, e); d.pic = b; d.ratio = (double)sw / sh; return !e;
}
void tell_pack(size_t k) {
    const Pack& p = packs[k]; int have = 0; for (size_t i = 0; i < p.d.size(); ++i) { const bool h = !there(p, p.d[i]).empty(); have += h; char r[24]; snprintf(r, sizeof r, "%.4f", p.d[i].ratio); tell("{\"kind\":\"decal\"" + num("pack", k + 1) + num("i", i + 1) + num("n", p.d.size()) + str("name", narrow(p.d[i].file.stem().wstring())) + str("pic", p.d[i].pic) + ",\"ratio\":" + r + yes("have", h) + "}"); }
    tell("{\"kind\":\"pack\"" + num("i", k + 1) + num("n", packs.size()) + str("name", p.name) + str("by", p.by) + num("count", p.d.size()) + num("have", have) + "}");
}
void list_packs() {
    std::error_code e; packs.clear(); std::vector<fs::path> dirs; for (auto& f : fs::directory_iterator(home / L"Decal Packs", e)) if (std::error_code e2; f.is_directory(e2)) dirs.push_back(f.path()); std::sort(dirs.begin(), dirs.end()); if (dirs.size() > 60) dirs.resize(60);
    std::vector<string> used; for (auto& at : dirs) {
        Pack p; p.at = at; p.name = narrow(at.filename().wstring()); std::ifstream t(at / L"pack.txt", std::ios::binary); for (string l; std::getline(t, l) && l.size() < 400;) { while (!l.empty() && (l.back() == '\r' || l.back() == ' ')) l.pop_back(); if (l.rfind("by = ", 0) == 0) p.by = l.substr(5, 40); if (l.rfind("name = ", 0) == 0 && l.size() > 7) p.name = l.substr(7, 40); }
        std::vector<fs::path> v; std::error_code e2; for (auto& f : fs::directory_iterator(at, e2)) if (picture(f.path())) v.push_back(f.path()); std::sort(v.begin(), v.end()); if (v.size() > 200) v.resize(200);
        for (auto& f : v) { if (stop) return; Decal d; d.file = f; if (small_picture(d)) { used.push_back(d.pic); p.d.push_back(d); } } if (!p.d.empty()) packs.push_back(p);
    }
    std::vector<fs::path> gone; for (auto& f : fs::directory_iterator(extras() / L"cache", e)) { const string n = narrow(f.path().filename().wstring()); if (n.rfind("d_", 0) == 0 && std::find(used.begin(), used.end(), n) == used.end()) gone.push_back(f.path()); } for (auto& f : gone) fs::remove(f, e);
    if (packs.empty()) tell("{\"kind\":\"pack\",\"i\":0,\"n\":0}"); for (size_t k = 0; k < packs.size(); ++k) tell_pack(k);
}
bool add(const Pack& p, const Decal& d) {
    if (!there(p, d).empty()) return true; std::error_code e; fs::create_directories(decals(), e); fs::path to = decals() / d.file.filename(); if (fs::exists(to, e)) to = decals() / (d.file.stem().wstring() + L" (" + clean(p.at.filename().wstring()) + L")" + d.file.extension().wstring()); if (fs::exists(to, e)) return false;
    Bytes b; return slurp(d.file, b) && write_all(to, b);
}
bool take(const Pack& p, const Decal& d) { const fs::path f = there(p, d); std::error_code e; return f.empty() || fs::remove(f, e); }  // only a copy that is still the same: one you changed stays
void pack_order(const string& how, size_t k, size_t i) {  // i 0: all of them
    if (k < 1 || k > packs.size() || i > packs[k - 1].d.size()) return; Pack& p = packs[k - 1]; int bad = 0, n = 0; for (size_t q = 0; q < p.d.size(); ++q) if (!i || q + 1 == i) { ++n; bad += !(how == "add" ? add(p, p.d[q]) : take(p, p.d[q])); }
    tell_pack(k - 1); const string what = n == 1 ? narrow(p.d[i ? i - 1 : 0].file.stem().wstring()) : p.name;
    if (bad) said("pack", false, how == "add" ? "Couldn't copy into My Decals" : "Couldn't remove it from My Decals"); else said("pack", true, how == "add" ? what + (n == 1 ? " is" : " decals are") + " in your Add Decal list" : what + " removed. Wraps you made keep it");
}

// ---- the community page ----
struct Net { HINTERNET h = nullptr; ~Net() { if (h) WinHttpCloseHandle(h); } };
string base_url() {  // https://raw.githubusercontent.com/<owner>/<repository>/<branch>/
    Bytes b; string u; if (slurp(extras() / L"community.txt", b, 4000)) for (size_t i = 0; i < b.size();) { string l; while (i < b.size() && b[i] != '\n') l += (char)b[i++]; ++i; while (!l.empty() && (unsigned char)l.back() <= 32) l.pop_back(); if (l.rfind("https://", 0) == 0 || l.rfind("http://127.0.0.1:", 0) == 0) { u = l; break; } }
    if (!u.empty() && u.back() != '/') u += '/'; return u;
}
int fetch(const string& url, Bytes& to, size_t most) {  // the server's answer (200: good), 0: no connection, -1: too big
    const wstring u = widen(url); URL_COMPONENTS c; memset(&c, 0, sizeof c); c.dwStructSize = sizeof c; wchar_t name[256] = {}, path[1024] = {}; c.lpszHostName = name; c.dwHostNameLength = 256; c.lpszUrlPath = path; c.dwUrlPathLength = 1024; if (!WinHttpCrackUrl(u.c_str(), 0, 0, &c)) return 0; const bool safe = c.nScheme == INTERNET_SCHEME_HTTPS;
    Net s, n, r; s.h = WinHttpOpen(L"Vice Wraps Extras/1.0", WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0); if (!s.h) s.h = WinHttpOpen(L"Vice Wraps Extras/1.0", WINHTTP_ACCESS_TYPE_DEFAULT_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0); if (!s.h) return 0; WinHttpSetTimeouts(s.h, 5000, 5000, 6000, 8000);
    n.h = WinHttpConnect(s.h, name, c.nPort, 0); if (!n.h) return 0; r.h = WinHttpOpenRequest(n.h, L"GET", path, nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, (safe ? WINHTTP_FLAG_SECURE : 0) | WINHTTP_FLAG_REFRESH); if (!r.h) return 0;
    if (!WinHttpSendRequest(r.h, WINHTTP_NO_ADDITIONAL_HEADERS, 0, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) || !WinHttpReceiveResponse(r.h, nullptr)) return 0; DWORD code = 0, size = sizeof code; if (!WinHttpQueryHeaders(r.h, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, WINHTTP_HEADER_NAME_BY_INDEX, &code, &size, WINHTTP_NO_HEADER_INDEX)) return 0; if (code != 200) return (int)code;
    to.clear(); static uint8_t b[65536]; for (;;) { if (stop) return 0; DWORD got = 0; if (!WinHttpReadData(r.h, b, sizeof b, &got)) return 0; if (!got) return 200; if (to.size() + got > most) return -1; to.insert(to.end(), b, b + got); }
}
string sha256(const Bytes& b) { BCRYPT_ALG_HANDLE a = nullptr; BCRYPT_HASH_HANDLE h = nullptr; uint8_t o[32] = {}; bool ok = BCryptOpenAlgorithmProvider(&a, BCRYPT_SHA256_ALGORITHM, nullptr, 0) == 0 && BCryptCreateHash(a, &h, nullptr, 0, nullptr, 0, 0) == 0 && BCryptHashData(h, (PUCHAR)b.data(), (ULONG)b.size(), 0) == 0 && BCryptFinishHash(h, o, 32, 0) == 0; if (h) BCryptDestroyHash(h); if (a) BCryptCloseAlgorithmProvider(a, 0); string s; char q[4]; if (ok) for (uint8_t c : o) { snprintf(q, sizeof q, "%02x", c); s += q; } return s; }
struct Wrap { string id, title, model, name, by, sha; int decals = 0; size_t size = 0; }; std::vector<Wrap> shared;  // the worker's
constexpr const char* ID = "abcdefghijklmnopqrstuvwxyz0123456789-";

// A wrap's file starts with: its kind, the car (length, letters), its name (length, UTF-16).
struct Head { uint64_t kind = 0; string car; wstring name; size_t name_at = 0, rest = 0; };
bool head_of(const Bytes& b, Head& h) {
    size_t at = 0; const auto u = [&](uint64_t& v) { if (b.size() - at < 8) return false; memcpy(&v, &b[at], 8); at += 8; return true; }; uint64_t n;
    if (!u(h.kind) || (h.kind != 0x3330575756565743ull && h.kind != 0x3130575756565743ull) || !u(n) || n > 59 || n > b.size() - at) return false; h.car.assign((const char*)b.data() + at, (size_t)n); at += (size_t)n; if (!only(h.car, "abcdefghijklmnopqrstuvwxyz0123456789_")) return false;
    h.name_at = at; if (!u(n) || n > 200 || n * 2 > b.size() - at) return false; h.name.resize((size_t)n); if (n) memcpy(h.name.data(), &b[at], (size_t)n * 2); h.rest = at + (size_t)n * 2; return h.rest < b.size();
}
fs::path wraps_folder() { return decals() / L"Wraps"; }
wstring got_name(const Wrap& w) { return clean(widen(w.name), 40) + L" by " + clean(widen(w.by), 24); }
fs::path got_file(const Wrap& w) { return wraps_folder() / (clean(widen(w.title)) + L" - " + clean(got_name(w), 80) + L".vww"); }
string id_of(const fs::path& f) { uint32_t h = 2166136261u; for (wchar_t c : low(f.stem().wstring())) h = (h ^ (uint32_t)c) * 16777619u; char o[12]; snprintf(o, sizeof o, "%07x", h >> 4); return o; }  // the same as in Vice Wraps
string stamp_of(const fs::path& f) {  // the same too; what it starts with is taken from its own list, in case that changes
    string kind = "18"; Bytes b; if (slurp(home / L"scripts" / L"vice_wraps" / L"wraps.txt", b)) { const string s(b.begin(), b.end()); if (const size_t p = s.find("stamp = \""); p != string::npos) { const size_t q = s.find('-', p); if (q != string::npos && only(s.substr(p + 9, q - p - 9), "0123456789") && q - p < 16) kind = s.substr(p + 9, q - p - 9); } }
    std::error_code e, e2; const auto n = fs::file_size(f, e); const auto t = fs::last_write_time(f, e2); char o[60]; snprintf(o, sizeof o, "-%llx-%llx", (unsigned long long)n, (unsigned long long)t.time_since_epoch().count()); return e || e2 ? "" : kind + o;
}
void tell_wrap(size_t i) { const Wrap& w = shared[i]; std::error_code e; tell("{\"kind\":\"wrap\"" + num("i", i + 1) + num("n", shared.size()) + str("id", w.id) + str("car", w.title) + str("model", w.model) + str("name", w.name) + str("by", w.by) + num("decals", w.decals) + yes("have", fs::exists(got_file(w), e)) + "}"); }
void list_wraps() {
    const string u = base_url(); if (u.empty()) { said("list", false, "scripts\\vice_extras\\community.txt has no address"); return; } Bytes b; const int c = fetch(u + "index.txt", b, 4u << 20);
    if (c != 200) { log("community list: " + std::to_string(c)); said("list", false, c == 404 ? "The Community page isn't open yet" : c == 0 ? "No connection to GitHub" : "GitHub didn't answer. Try again later"); return; }
    shared.clear(); size_t at = 0; while (at < b.size() && shared.size() < 2000) {
        std::vector<string> v(1); while (at < b.size() && b[at] != '\n') { if (b[at] == '\t') v.emplace_back(); else if (b[at] >= 32) v.back() += (char)b[at]; ++at; } ++at; if (v.size() < 10 || v[0] != "W") continue;
        Wrap w; w.id = v[1]; w.title = v[2].substr(0, 40); w.model = v[3]; w.name = v[4].substr(0, 60); w.by = v[5].substr(0, 40); w.decals = atoi(v[6].c_str()); w.size = strtoull(v[7].c_str(), nullptr, 10); w.sha = v[8];
        if (!only(w.id, ID) || w.id.size() > 60 || w.model.size() != 16 || !only(w.model, "0123456789ABCDEF") || w.sha.size() != 64 || !only(w.sha, "0123456789abcdef") || clean(widen(w.name)).empty() || clean(widen(w.by)).empty() || clean(widen(w.title)).empty()) continue; shared.push_back(w);
    }
    for (size_t i = 0; i < shared.size(); ++i) tell_wrap(i); said("list", true, "", num("n", shared.size()));
}
const Wrap* wrap_with(const string& id) { for (auto& w : shared) if (w.id == id) return &w; return nullptr; }
void get_picture(const string& id) {
    const Wrap* w = wrap_with(id); if (!w) return; const string n = "w_" + w->sha.substr(0, 16) + ".png"; const fs::path to = extras() / L"cache" / n; std::error_code e; bool ok = fs::exists(to, e);
    if (!ok) { Bytes b; uint32_t x = 0, y = 0; if (fetch(base_url() + "previews/" + id + ".png", b, 2u << 20) == 200 && png_size(b, x, y) && x <= 1024 && y <= 1024) { fs::create_directories(to.parent_path(), e); ok = write_all(to, b); } } tell("{\"kind\":\"pic\"" + str("id", id) + str("pic", ok ? n : "") + "}");
}
void get_wrap(const string& id) {
    const Wrap* w = wrap_with(id); if (!w) return; const auto bad = [&](const string& t) { log("get " + id + ": " + t); said("get", false, t, str("id", id)); }; Bytes b; const int c = fetch(base_url() + "wraps/" + id + ".vww", b, 40u << 20);
    if (c != 200) { bad(c == 404 ? "That wrap isn't there anymore" : c == -1 ? "That file is too big" : "The download didn't work. Try again"); return; } if (sha256(b) != w->sha) { bad("The download came out broken. Try again"); return; }
    Head h; if (!head_of(b, h)) { bad("That isn't a wrap this version can open"); return; }
    const wstring name = got_name(*w); Bytes o(b.begin(), b.begin() + (long)h.name_at); const uint64_t n = name.size(); const auto* p = (const uint8_t*)&n; o.insert(o.end(), p, p + 8); p = (const uint8_t*)name.data(); o.insert(o.end(), p, p + n * 2); o.insert(o.end(), b.begin() + (long)h.rest, b.end());  // so that it never takes the place of one of your own
    std::error_code e; fs::create_directories(wraps_folder(), e); const fs::path to = got_file(*w); if (!write_all(to, o)) { bad("Couldn't save into My Decals\\Wraps"); return; }
    for (size_t i = 0; i < shared.size(); ++i) if (&shared[i] == w) tell_wrap(i); said("get", true, w->name + " downloaded", str("id", id) + str("wrap", id_of(to)) + str("stamp", stamp_of(to)) + str("model", w->model) + str("car", w->title));
}
// ---- sharing: a zip with the wrap and its picture ----
uint32_t crc32(const Bytes& b) { uint32_t c = ~0u; for (uint8_t x : b) { c ^= x; for (int k = 0; k < 8; ++k) c = c >> 1 ^ (c & 1 ? 0xEDB88320u : 0); } return ~c; }
Bytes zip(const std::vector<std::pair<string, Bytes>>& files) {  // nothing is packed smaller: PNGs already are
    Bytes o, dir; const auto put = [](Bytes& t, uint32_t v, int n) { for (int i = 0; i < n; ++i) t.push_back((uint8_t)(v >> i * 8)); };
    for (auto& [n, b] : files) { const uint32_t at = (uint32_t)o.size(), c = crc32(b), s = (uint32_t)b.size(); const auto same = [&](Bytes& t) { put(t, 20, 2); put(t, 0x800, 2); put(t, 0, 2); put(t, 0, 2); put(t, 0x5A21, 2); put(t, c, 4); put(t, s, 4); put(t, s, 4); put(t, (uint32_t)n.size(), 2); put(t, 0, 2); };
        put(o, 0x04034B50, 4); same(o); o.insert(o.end(), n.begin(), n.end()); o.insert(o.end(), b.begin(), b.end()); put(dir, 0x02014B50, 4); put(dir, 20, 2); same(dir); put(dir, 0, 2); put(dir, 0, 2); put(dir, 0, 2); put(dir, 0, 4); put(dir, at, 4); dir.insert(dir.end(), n.begin(), n.end()); }
    const uint32_t at = (uint32_t)o.size(); o.insert(o.end(), dir.begin(), dir.end()); put(o, 0x06054B50, 4); put(o, 0, 4); put(o, (uint32_t)files.size(), 2); put(o, (uint32_t)files.size(), 2); put(o, (uint32_t)dir.size(), 4); put(o, at, 4); put(o, 0, 2); return o;
}
string page_url() {  // where a wrap is handed in: the repository's own page
    const string u = base_url(), raw = "https://raw.githubusercontent.com/"; if (u.rfind(raw, 0) != 0) return ""; const size_t a = u.find('/', raw.size()), b = a == string::npos ? a : u.find('/', a + 1); if (b == string::npos) return ""; const string r = u.substr(raw.size(), b - raw.size()); return only(r, "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_./") ? "https://github.com/" + r + "/issues/new?template=share-a-wrap.yml" : "";
}
void share(const string& id) {
    std::error_code e; fs::path from; for (auto& f : fs::directory_iterator(wraps_folder(), e)) if (low(f.path().extension().wstring()) == L".vww" && id_of(f.path()) == id) from = f.path(); if (from.empty()) { said("share", false, "That wrap isn't in My Decals\\Wraps"); return; }
    std::vector<std::pair<string, Bytes>> v(1); v[0].first = "wrap.vww"; Head h; if (!slurp(from, v[0].second, 40u << 20) || !head_of(v[0].second, h)) { said("share", false, "That wrap couldn't be read"); return; } if (Bytes p; slurp(home / L"scripts" / L"vice_wraps" / ("wrap_" + id + ".png"), p, 2u << 20)) v.push_back({"preview.png", p}); else { said("share", false, "Put the wrap on your car once, then share it"); return; }
    const Bytes z = zip(v); if (z.size() > 24u << 20) { said("share", false, "It's over 24 MB. Use fewer or smaller pictures"); return; } const fs::path to = decals() / L"Share" / (from.stem().wstring() + L".zip"); fs::create_directories(to.parent_path(), e); if (!write_all(to, z)) { said("share", false, "Couldn't save into My Decals\\Share"); return; }
    if (const string u = page_url(); !u.empty() && !GetEnvironmentVariableA("VWEXTRAS_QUIET", nullptr, 0)) { ShellExecuteW(nullptr, L"open", L"explorer.exe", (L"/select,\"" + to.wstring() + L"\"").c_str(), nullptr, SW_SHOWNORMAL); ShellExecuteW(nullptr, L"open", widen(u).c_str(), nullptr, nullptr, SW_SHOWNORMAL); } said("share", true, "Drop the zip on the page that opened in your browser");
}

// ---- the worker: files, pictures and the internet, never in the game's own time ----
std::thread* worker = nullptr; std::mutex jobs_lock; std::condition_variable jobs_go; std::deque<string> jobs;
void do_job(const string& s) {
    size_t a = 0, b = 0; char how[8] = {}; if (s == "packs") list_packs(); else if (s == "community") list_wraps(); else if (sscanf(s.c_str(), "%7s %zu %zu", how, &a, &b) == 3 && (!strcmp(how, "add") || !strcmp(how, "take"))) pack_order(how, a, b);
    else if (s.rfind("pic ", 0) == 0) get_picture(s.substr(4)); else if (s.rfind("get ", 0) == 0) get_wrap(s.substr(4)); else if (s.rfind("share ", 0) == 0 && only(s.substr(6), "0123456789abcdef")) share(s.substr(6));
}
void work() {
    SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_BELOW_NORMAL); CoInitializeEx(nullptr, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE); Gdiplus::GdiplusStartupInput in; ULONG_PTR tok = 0; Gdiplus::GdiplusStartup(&tok, &in, nullptr);
    for (;;) { string s; { std::unique_lock<std::mutex> g(jobs_lock); jobs_go.wait(g, [] { return stop || !jobs.empty(); }); if (stop) break; s = jobs.front(); jobs.pop_front(); } try { do_job(s); } catch (const std::exception& x) { said("problem", false, string("Something went wrong: ") + x.what()); } }
    Gdiplus::GdiplusShutdown(tok); CoUninitialize();
}
void VISE_CALL on_request(void*, vise_str_view_t, vise_str_view_t p) {
    string s(p.data ? p.data : "", p.data ? p.len : 0); if (s.size() < 3 || s.size() > 120 || s.front() != '"' || s.back() != '"') return; s = s.substr(1, s.size() - 2); if (!only(s, "abcdefghijklmnopqrstuvwxyz0123456789- ")) return;
    std::lock_guard<std::mutex> g(jobs_lock); if (jobs.size() > 40 || std::find(jobs.begin(), jobs.end(), s) != jobs.end()) return; if (!worker) worker = new std::thread(work); if (s.rfind("pic ", 0) == 0) jobs.push_back(s); else { auto at = std::find_if(jobs.begin(), jobs.end(), [](const string& q) { return q.rfind("pic ", 0) == 0; }); jobs.insert(at, s); } jobs_go.notify_one();  // pictures wait for what was clicked
}
void VISE_CALL on_tick(void*, double) {
    static constexpr char name[] = "vwextras:reply"; for (int i = 0; i < 24; ++i) { string s; { std::lock_guard<std::mutex> g(out_lock); if (out.empty()) return; s = std::move(out.front()); out.pop_front(); } host->emit_event(host->ctx, {name, sizeof name - 1}, {s.data(), s.size()}, VISE_EVENT_EMIT_EXCLUDE_SELF); }
}
}  // namespace

VISE_PLUGIN_ENTRY(const vise_host_api_v1* h, vise_plugin_info_v1* info) {
    if (!h || !info || h->abi_major != VISE_ABI_MAJOR || h->abi_minor < 3 || h->size < offsetof(vise_host_api_v1, emit_event) + sizeof h->emit_event) return VISE_ERR_ABI_MISMATCH;
    if (const auto st = vise::fill_info(info, "vice-wraps-extras", "1.0.0", "arcanne"); st != VISE_OK) return st; info->abi_minor = 3; host = h;
    static wchar_t full[4096]; HMODULE me = nullptr; GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (const wchar_t*)&host, &me); GetModuleFileNameW(me, full, 4096); home = fs::path(full).parent_path().parent_path();
    static constexpr char name[] = "vwextras:order"; vise_handle_t t{}, e{}; if (const auto st = h->register_tick(h->ctx, &on_tick, nullptr, &t); st != VISE_OK) return st; return h->subscribe_event(h->ctx, {name, sizeof name - 1}, &on_request, nullptr, &e);
}
VISE_PLUGIN_SHUTDOWN(const vise_host_api_v1*) { { std::lock_guard<std::mutex> g(jobs_lock); stop = true; } jobs_go.notify_all(); if (worker) { worker->join(); delete worker; worker = nullptr; } }
