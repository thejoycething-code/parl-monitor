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
$SIG{ALRM} = sub {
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
