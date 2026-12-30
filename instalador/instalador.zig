const std = @import("std");
const windows = std.os.windows;
extern "user32" fn MessageBoxW(?windows.HWND, [*:0]const u16, [*:0]const u16, u32) callconv(.C) i32;
const payload = @embedFile("payload.zip");

fn msg(text: [*:0]const u16, flags: u32) i32 {
    return MessageBoxW(null, text, std.unicode.utf8ToUtf16LeStringLiteral("Mestre Farm Overlay"), flags);
}

pub fn main() !void {
    var arena = std.heap.ArenaAllocator.init(std.heap.page_allocator);
    const alloc = arena.allocator();
    const ask = msg(std.unicode.utf8ToUtf16LeStringLiteral("Instalar o Mestre Farm Overlay?\n\nEle será instalado na sua pasta de usuário, com atalho na Área de Trabalho e no Menu Iniciar. Não precisa instalar Python."), 0x24); // MB_YESNO|MB_ICONQUESTION
    if (ask != 6) return; // IDYES
    const tmp = std.process.getEnvVarOwned(alloc, "TEMP") catch "C:\\Windows\\Temp";
    const zip_path = try std.fs.path.join(alloc, &.{ tmp, "MestreFarmPayload.zip" });
    try std.fs.cwd().writeFile(.{ .sub_path = zip_path, .data = payload });
    const local = std.process.getEnvVarOwned(alloc, "LOCALAPPDATA") catch return error.NoLocalAppData;
    const dest = try std.fs.path.join(alloc, &.{ local, "MestreFarm" });
    const script = try std.fmt.allocPrint(alloc,
        \\$ErrorActionPreference='Stop'
        \\$dest='{s}'
        \\New-Item -ItemType Directory -Force -Path $dest | Out-Null
        \\Expand-Archive -LiteralPath '{s}' -DestinationPath $dest -Force
        \\$ws=New-Object -ComObject WScript.Shell
        \\foreach($p in @([Environment]::GetFolderPath('Desktop'), (Join-Path ([Environment]::GetFolderPath('Programs')) ''))){{
        \\  $lnk=$ws.CreateShortcut((Join-Path $p 'Mestre Farm.lnk'))
        \\  $lnk.TargetPath=Join-Path $dest 'MestreFarm.exe'
        \\  $lnk.WorkingDirectory=$dest
        \\  $lnk.Description='Mestre Farm Overlay - Path of Exile 2'
        \\  $lnk.IconLocation=(Join-Path $dest 'MestreFarm.ico')
        \\  $lnk.Save()
        \\}}
        \\Start-Process (Join-Path $dest 'MestreFarm.exe') -WorkingDirectory $dest
    , .{ dest, zip_path });
    var child = std.process.Child.init(&.{ "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script }, alloc);
    child.stdin_behavior = .Ignore;
    child.stdout_behavior = .Ignore;
    child.stderr_behavior = .Ignore;
    const term = try child.spawnAndWait();
    if (term != .Exited or term.Exited != 0) {
        _ = msg(std.unicode.utf8ToUtf16LeStringLiteral("Não consegui concluir a instalação. Tente de novo ou baixe o pacote completo nas Releases do GitHub."), 0x10);
        return;
    }
    _ = msg(std.unicode.utf8ToUtf16LeStringLiteral("Instalado! O Mestre Farm já abriu: clique na bolinha sobre o jogo para abrir a telinha.\n\nAtalhos criados na Área de Trabalho e no Menu Iniciar."), 0x40);
}
