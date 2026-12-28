# Import signatures

The UTF-8 tables have three tab-separated fields. The first is a DLL stem or a
library family. The second is a case-sensitive symbol name. The last is one C
declaration. Rows with the family `type` define shared types before use. Lines
starting with `#` are ignored. The index lets the reader parse just the signatures
that a program imports.

Run `gutted.tools.types.main check` from the repository root to validate both
pointer widths. `make MODULE HEADER` writes an indexed table from a normalized
header with one declaration per line. `coverage LIST` reads one binary path per
line and reports matches and the most frequent omissions.

## Sources and licenses

The catalogs cover selected interfaces from public headers in Zig's
`lib/libc/include` and compiler runtime documentation. The tables replace platform
aliases with their underlying C types, use opaque pointers for some handles,
callbacks and records, and omit source-only qualifiers. The one-based format
and buffer-length annotations describe the API contract where known. They were
added during normalization. The `_Noreturn` annotations come from declarations.

* The fortified `printf` family in `posix.tsv` follows the glibc
  [stdio declarations](https://sourceware.org/git/?p=glibc.git;a=blob;f=libio/bits/stdio2-decl.h).
  The check flag precedes the format string. The buffer variants also take
  the object size. The macOS control flow sample uses `__snprintf_chk`.
* The `__isoc99_scanf`, `__isoc99_sscanf` and `__isoc99_fscanf` declarations
  follow the ISO C99 redirects in glibc's
  [stdio.h](https://sourceware.org/git/?p=glibc.git;a=blob;f=libio/stdio.h).
* The [LSB interface for `__stack_chk_fail`](https://refspecs.linuxfoundation.org/LSB_5.0.0/LSB-Core-generic/LSB-Core-generic/baselib---stack-chk-fail-1.html)
  takes no arguments and never returns. The Linux and macOS samples both use it.
* The `warn`, `warnx`, `err` and `errx` declarations follow the BSD
  [err.h interface](https://man.openbsd.org/warn.3). The warning functions take
  the format first. The terminating functions take an exit status before the format.
* The `libgcc_s` entries in `posix.tsv` describe the soft-float, parity, population-count,
  first-set-bit, zero-count, redundant sign-bit, integer arithmetic and conversion helpers.
  The declarations use `int` for 32-bit integer operands and results, `long long` for
  64-bit ones, and GCC `__int128` types for 128-bit operands and results. The wide
  declarations apply to targets supporting the GCC 128-bit integer ABI. Comparison
  helpers are omitted because their result width depends on the target ABI.
  [GCC soft-float routines](https://gcc.gnu.org/onlinedocs/gccint/Soft-float-library-routines.html)
  · [GCC integer routines](https://gcc.gnu.org/onlinedocs/gccint/Integer-library-routines.html)
* The other rows in `c.tsv` and `posix.tsv` use musl's `generic-musl` headers under the MIT license.
  The public header exception in musl's COPYRIGHT permits omission of the
  copyright and permission notices. The headers are `ctype.h`, `dlfcn.h`,
  `fcntl.h`, `math.h`, `pthread.h`, `stdio.h`, `stdlib.h`, `string.h`, `strings.h`,
  `sys/epoll.h`, `sys/mman.h`, `sys/socket.h`, `sys/stat.h`, `time.h`, `unistd.h`
  and `wchar.h`.
* `windows.tsv` uses mingw-w64's `any-windows-any` headers. The following
  explicitly place their contents in the public domain. They are `consoleapi.h`,
  `corecrt_startup.h`, `evntprov.h`, `excpt.h`, `locale.h`, `math.h`, `new.h`,
  `corecrt.h`, `process.h`, `stdio.h`, `stdlib.h`, `string.h`, `winreg.h` and
  `winsock2.h`. The declarations from `mingw/crt/crtexe.c` and
  `mingw/misc/{ucrt__getmainargs,ucrt__wgetmainargs,ucrt_amsg_exit}.c`
  have the same public-domain notice.
* The remaining mingw-w64 headers used in `windows.tsv` use the project's
  [Zope Public License 2.1](LICENSE.mingw). They are `combaseapi.h`,
  `debugapi.h`, `errhandlingapi.h`, `fileapi.h`, `handleapi.h`, `heapapi.h`,
  `interlockedapi.h`, `libloaderapi.h`, `memoryapi.h`, `processenv.h`,
  `processthreadsapi.h`, `profileapi.h`, `stringapiset.h`, `synchapi.h`,
  `sysinfoapi.h`, `threadpoolapiset.h`, `timezoneapi.h`, `winbase.h`, `winnt.h`,
  `securitybaseapi.h` and `winuser.h`.
