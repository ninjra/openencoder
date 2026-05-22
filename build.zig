// SPDX-License-Identifier: Apache-2.0 OR Commercial
const std = @import("std");

const ReleaseTarget = struct {
    id: []const u8,
    target: std.Target.Query,
};

const release_targets = [_]ReleaseTarget{
    .{
        .id = "x86_64-linux-gnu",
        .target = .{ .cpu_arch = .x86_64, .os_tag = .linux, .abi = .gnu },
    },
    .{
        .id = "x86_64-windows-gnu",
        .target = .{ .cpu_arch = .x86_64, .os_tag = .windows, .abi = .gnu },
    },
    .{
        .id = "x86_64-macos",
        .target = .{ .cpu_arch = .x86_64, .os_tag = .macos },
    },
};

pub fn build(b: *std.Build) void {
    const optimize = b.standardOptimizeOption(.{ .preferred_optimize_mode = .ReleaseSmall });

    inline for (release_targets) |record| {
        const target = b.resolveTargetQuery(record.target);
        const root_module = b.createModule(.{
            .root_source_file = b.path("src/openencoder_origamold_payload.zig"),
            .target = target,
            .optimize = optimize,
            .link_libc = false,
        });

        const exe = b.addExecutable(.{
            .name = "openencoder-origamold-payload",
            .root_module = root_module,
        });
        exe.root_module.strip = true;

        const installed = b.addInstallArtifact(exe, .{
            .dest_dir = .{ .override = .{ .custom = record.id } },
        });
        b.getInstallStep().dependOn(&installed.step);
    }

    const native_target = b.standardTargetOptions(.{});
    const native_module = b.createModule(.{
        .root_source_file = b.path("src/openencoder_origamold_payload.zig"),
        .target = native_target,
        .optimize = optimize,
    });
    native_module.strip = true;
    const tests = b.addTest(.{ .root_module = native_module });
    const run_tests = b.addRunArtifact(tests);
    const test_step = b.step("test", "Run OpenEncoder Origamold payload Zig tests");
    test_step.dependOn(&run_tests.step);
}
