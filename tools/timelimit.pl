#!/usr/bin/perl
# timelimit.pl SECONDS COMMAND [ARGS...]
#
# Runs COMMAND in a process group of its own and, at SECONDS, kills the
# WHOLE group (TERM, then KILL five seconds later) and exits 142, the status
# the old `perl -e 'alarm shift; exec @ARGV'` gave. macOS ships no timeout(1).
#
# Why not the old one-liner (2 November 2026). Its alarm killed only the
# command itself. On 29 October vote-verdicts-judge reached its 5400s limit,
# the job's bash died, and what it had started lived on still holding the
# job's stdout -- the pipe into mini_run's `tee` -- so tee never saw EOF,
# mini_run never reached its cleanup, and the runner lock stayed held for
# over nine hours: sd-weekly, cl-weekly and co-weekly each waited their two
# hours and gave up. Killing the group closes every copy of the pipe.
#
# On a normal exit the group is left alone: a job may start something on
# purpose that outlives it (monday-publish queues deploy-tracker behind it).
use strict;
use warnings;

my $secs = shift @ARGV;
die "usage: timelimit.pl SECONDS COMMAND [ARGS...]\n" unless defined $secs && @ARGV;

my $pid = fork();
die "timelimit: fork: $!\n" unless defined $pid;
if ($pid == 0) {
    setpgrp(0, 0);
    exec { $ARGV[0] } @ARGV or do { print STDERR "timelimit: exec $ARGV[0]: $!\n"; exit 127 };
}
setpgrp($pid, $pid);   # also from here, so the group exists before any kill

# Passed on, so stopping the wrapper (launchctl, Ctrl-C) stops the job too.
for my $sig (qw(TERM INT HUP)) {
    $SIG{$sig} = sub { kill $sig, -$pid; };
}
# A publish in flight is never cut (13 November 2026): tools/db_state.py and
# tools/raw_state.py --push hold the file named by PUBLISH_GUARD (their pid)
# while they upload, and a job out of time waits up to PUBLISH_GRACE seconds
# (default 900) for it to clear. sp-weekly was stopped mid-publish that
# morning: its manifest went live without its sidecar, and every later
# publish refused until the sidecar was adopted by hand.
sub publishing {
    my $guard = $ENV{PUBLISH_GUARD};
    return 0 unless $guard && open(my $fh, '<', $guard);
    my $holder = <$fh>;
    close $fh;
    return 0 unless defined $holder && $holder =~ /^(\d+)/;
    return kill(0, $1) ? 1 : 0;
}
$SIG{ALRM} = sub {
    my $grace = $ENV{PUBLISH_GRACE} // 900;
    if (publishing()) {
        print STDERR "timelimit: out of time, but a publish is in flight; waiting up to ${grace}s for it\n";
        my $waited = 0;
        while (publishing() && $waited < $grace) {
            last if waitpid($pid, 1) > 0;    # WNOHANG: the job finished on its own
            sleep 2;
            $waited += 2;
        }
        # The job's own last lines after its publish (the exit code): a few
        # seconds to finish on its own, rather than a false "timed out".
        for (publishing() ? () : (1 .. 10)) {
            if (waitpid($pid, 1) > 0) {
                my $st = $?;
                exit(($st & 127) ? 128 + ($st & 127) : ($st >> 8));
            }
            sleep 1;
        }
    }
    kill 'TERM', -$pid;
    sleep 5;
    kill 'KILL', -$pid;
    waitpid($pid, 0);
    exit 142;
};
alarm $secs;
while (waitpid($pid, 0) == -1) {
    last unless $!{EINTR};
}
alarm 0;
my $st = $?;
exit(($st & 127) ? 128 + ($st & 127) : ($st >> 8));
