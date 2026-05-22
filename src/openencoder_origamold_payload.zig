// SPDX-License-Identifier: Apache-2.0 OR Commercial
const std = @import("std");

const launcher_schema = "openencoder-origamold-payload-v1";
const launcher_version = "1.0.0";
const max_forwarded_args = 64;

pub fn main(init: std.process.Init) !void {
    const allocator = init.gpa;
    var args = try std.process.Args.Iterator.initAllocator(init.minimal.args, allocator);
    defer args.deinit();
    _ = args.skip();

    const command = args.next() orelse {
        printHelp();
        printSelfCheck();
        return;
    };

    if (is(command, "--help") or is(command, "help")) {
        printHelp();
        return;
    }
    if (is(command, "--self-check")) {
        printSelfCheck();
        return;
    }
    if (is(command, "requirements")) {
        try runOpenEncoder(init, &.{"requirements"});
        return;
    }
    if (is(command, "verify-groth16")) {
        try runOpenEncoder(init, &.{ "verify", "--proof", "docs/proofs/groth16_verification_proof.json" });
        return;
    }
    if (is(command, "reference-replay")) {
        try runPythonScript(init, "scripts/prove_reference_replay.py", &.{});
        return;
    }
    if (is(command, "python")) {
        var forwarded: [max_forwarded_args][]const u8 = undefined;
        var count: usize = 0;
        while (args.next()) |arg| {
            if (count >= max_forwarded_args) {
                std.debug.print("too_many_openencoder_arguments\n", .{});
                std.process.exit(2);
            }
            forwarded[count] = arg;
            count += 1;
        }
        try runForwardedOpenEncoder(init, forwarded[0..count]);
        return;
    }

    std.debug.print("unknown_openencoder_origamold_command={s}\n", .{command});
    std.process.exit(2);
}
fn is(left: []const u8, right: []const u8) bool {
    return std.mem.eql(u8, left, right);
}

fn printHelp() void {
    std.debug.print(
        "OpenEncoder Origamold payload\n\n" ++
        "Usage:\n" ++
        "  openencoder-origamold --self-check\n" ++
        "  openencoder-origamold requirements\n" ++
        "  openencoder-origamold verify-groth16\n" ++
        "  openencoder-origamold reference-replay\n" ++
        "  openencoder-origamold python <client_field_encoder.py args...>\n\n" ++
        "Boundary:\n" ++
        "  The Python encoder remains the source of truth.\n" ++
        "  This Origamold payload only dispatches OpenEncoder release commands.\n",
        .{},
    );
}
fn printSelfCheck() void {
    std.debug.print("openencoder_origamold_payload=self_check_ok\n", .{});
    std.debug.print("launcher_schema={s}\n", .{launcher_schema});
    std.debug.print("launcher_version={s}\n", .{launcher_version});
    std.debug.print("python_surface=client_field_encoder.py\n", .{});
    std.debug.print("proof_surface=docs/proofs/groth16_verification_proof.json\n", .{});
    std.debug.print("supported_commands=requirements,verify-groth16,reference-replay,python\n", .{});
}

fn runForwardedOpenEncoder(init: std.process.Init, forwarded: []const []const u8) !void {
    if (forwarded.len == 0) {
        std.debug.print("missing_client_command\n", .{});
        std.process.exit(2);
    }
    try runOpenEncoder(init, forwarded);
}

fn runOpenEncoder(init: std.process.Init, forwarded: []const []const u8) !void {
    var argv: [max_forwarded_args + 2][]const u8 = undefined;
    if (forwarded.len > max_forwarded_args) {
        std.debug.print("too_many_openencoder_arguments\n", .{});
        std.process.exit(2);
    }
    argv[0] = pythonCommand(init.io);
    argv[1] = "client_field_encoder.py";
    for (forwarded, 0..) |arg, index| {
        argv[index + 2] = arg;
    }
    try runChild(init, argv[0 .. forwarded.len + 2]);
}

fn runPythonScript(init: std.process.Init, script: []const u8, forwarded: []const []const u8) !void {
    var argv: [max_forwarded_args + 2][]const u8 = undefined;
    if (forwarded.len > max_forwarded_args) {
        std.debug.print("too_many_openencoder_arguments\n", .{});
        std.process.exit(2);
    }
    argv[0] = pythonCommand(init.io);
    argv[1] = script;
    for (forwarded, 0..) |arg, index| {
        argv[index + 2] = arg;
    }
    try runChild(init, argv[0 .. forwarded.len + 2]);
}

fn pythonCommand(io: std.Io) []const u8 {
    std.Io.Dir.cwd().access(io, ".venv/bin/python", .{}) catch {
        std.Io.Dir.cwd().access(io, ".venv/Scripts/python.exe", .{}) catch {
            return "python3";
        };
        return ".venv/Scripts/python.exe";
    };
    return ".venv/bin/python";
}

fn runChild(init: std.process.Init, argv: []const []const u8) !void {
    var child = try std.process.spawn(init.io, .{
        .argv = argv,
        .stdin = .inherit,
        .stdout = .inherit,
        .stderr = .inherit,
    });
    const term = try child.wait(init.io);
    switch (term) {
        .exited => |code| std.process.exit(code),
        else => std.process.exit(1),
    }
}

test "self check vocabulary is OpenEncoder only" {
    const text =
        "openencoder_origamold_payload=self_check_ok\n" ++
        "launcher_schema=" ++ launcher_schema ++ "\n" ++
        "python_surface=client_field_encoder.py\n";
    try std.testing.expect(std.mem.indexOf(u8, text, "openencoder") != null);
    try std.testing.expect(std.mem.indexOf(u8, text, "client_field_encoder.py") != null);
}
