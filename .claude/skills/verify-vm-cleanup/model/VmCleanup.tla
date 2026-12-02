----------------------------- MODULE VmCleanup -----------------------------
\* Who still has to delete each Lima VM? Paths are in backend/src/loom_code.
\* A step here is one DB transaction, limactl command, or change to a process.
EXTENDS FiniteSets

CONSTANTS
    Runs, Replies, Workers,
    LateRunProcess,    \* A run's process can outlive its worker until after the next one takes the lock
    LateCommand,       \* `limactl clone` can outlive the process that started it
    Variant            \* "code", or a change to it (see check.py)

Jobs == Runs \cup Replies \* A run's VM is named after the run, and a reply's after its chat
None == "none"

VARIABLES
    status, \* Jobs: in the DB. "ended" is success, failed or cancelled.
    agent,  \* Jobs: what Agent._context is doing, in the run's process or the worker's chat thread
    clone,  \* Jobs: whether `limactl clone` is running
    vm,     \* Jobs: whether the VM exists, even partly
    pc,     \* Workers: the main thread's next step
    todo,   \* Workers: the runs and replies in run_worker's loop that still need discard_sandbox
    current \* Workers: the run in execute_run

vars == <<status, agent, clone, vm, pc, todo, current>>

Unfinished == {"running", "cancelling"} \* core/tasks/run_store.py UNFINISHED
Alive == {"working", "creating", "using", "stopped", "saved"}
Startup == {"list_runs", "list_replies", "discard", "end_runs", "fail_replies"}
Loop == {"idle", "spawn", "watch", "kill", "exited", "end_run"}

TypeOK ==
    /\ status \in [Jobs -> {"pending", "running", "cancelling", "ended", "deleted"}]
    /\ agent \in [Jobs -> Alive \cup {None, "exited", "crashed"}]
    /\ clone \in [Jobs -> BOOLEAN]
    /\ vm \in [Jobs -> BOOLEAN]
    /\ pc \in [Workers -> {"off", "waiting"} \cup Startup \cup Loop]
    /\ todo \in [Workers -> SUBSET Jobs]
    /\ current \in [Workers -> Runs \cup {None}]

\* If a VM exists, its run or reply is unfinished in the DB, so the next worker will find
\* it, or a worker still has it on its list. Otherwise, no worker will delete the VM.
NoForgottenVM ==
    \A j \in Jobs : vm[j] => (status[j] \in Unfinished \/ \E w \in Workers : j \in todo[w])

Init ==
    /\ status = [j \in Jobs |-> "pending"]
    /\ agent = [j \in Jobs |-> None]
    /\ clone = [j \in Jobs |-> FALSE]
    /\ vm = [j \in Jobs |-> FALSE]
    /\ pc = [w \in Workers |-> "off"]
    /\ todo = [w \in Workers |-> {}]
    /\ current = [w \in Workers |-> None]

HasLock(w) == pc[w] \in Startup \cup Loop
UnfinishedIn(jobs) == {j \in jobs : status[j] \in Unfinished}
End(jobs) == [j \in Jobs |-> IF j \in jobs THEN "ended" ELSE status[j]]

\* A killed clone can leave part of a VM
KillClones(jobs) ==
    /\ clone' = [j \in Jobs |-> IF j \in jobs THEN FALSE ELSE clone[j]]
    /\ vm' \in {v \in [Jobs -> BOOLEAN] :
                  \A j \in Jobs : IF j \in jobs /\ clone[j] THEN (vm[j] => v[j]) ELSE v[j] = vm[j]}

------------------------------------------------------------------------------
\* core/worker/worker.py: worker_lock and the start of run_worker

StartWorker(w) ==
    /\ pc[w] = "off"
    /\ pc' = [pc EXCEPT ![w] = "waiting"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

TakeLock(w) ==
    /\ pc[w] = "waiting"
    /\ Variant = "no_lock" \/ \A other \in Workers : ~HasLock(other)
    \* Unless LateRunProcess, the processes of stopped workers have stopped too
    /\ LateRunProcess \/ \A r \in Runs :
         agent[r] \in Alive => \E other \in Workers : current[other] = r
    /\ pc' = [pc EXCEPT ![w] = IF Variant = "end_before_startup_discard"
                                 THEN "end_runs" ELSE "list_runs"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

\* RunStore.list_unfinished_runs
ListUnfinishedRuns(w) ==
    /\ pc[w] = "list_runs"
    /\ todo' = [todo EXCEPT ![w] = UnfinishedIn(Runs)]
    /\ pc' = [pc EXCEPT ![w] = "list_replies"]
    /\ UNCHANGED <<status, agent, clone, vm, current>>

\* ChatStore.list_chats_with_running_reply, which includes cancelling replies
ListRunningReplies(w) ==
    /\ pc[w] = "list_replies"
    /\ todo' = [todo EXCEPT ![w] = @ \cup
                  IF Variant = "replies_list_running_only"
                    THEN {c \in Replies : status[c] = "running"} ELSE UnfinishedIn(Replies)]
    /\ pc' = [pc EXCEPT ![w] = "discard"]
    /\ UNCHANGED <<status, agent, clone, vm, current>>

\* discard_sandbox -> LimaSandboxProvider.discard -> `limactl delete --force`
DiscardInterrupted(w, j) ==
    /\ pc[w] = "discard"
    /\ j \in todo[w]
    /\ vm' = IF Variant = "no_startup_discard" THEN vm ELSE [vm EXCEPT ![j] = FALSE]
    /\ todo' = [todo EXCEPT ![w] = @ \ {j}]
    /\ UNCHANGED <<status, agent, clone, pc, current>>

FinishDiscarding(w) ==
    /\ pc[w] = "discard"
    /\ todo[w] = {}
    /\ pc' = [pc EXCEPT ![w] = IF Variant = "end_before_startup_discard"
                                 THEN "idle" ELSE "end_runs"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

\* RunStore.end_interrupted_runs
EndInterruptedRuns(w) ==
    /\ pc[w] = "end_runs"
    /\ status' = End(UnfinishedIn(Runs))
    /\ todo' = IF Variant = "end_before_startup_discard"
                 THEN [todo EXCEPT ![w] = UnfinishedIn(Runs)] ELSE todo
    /\ pc' = [pc EXCEPT ![w] = "fail_replies"]
    /\ UNCHANGED <<agent, clone, vm, current>>

\* ChatStore.fail_running_replies
FailRunningReplies(w) ==
    /\ pc[w] = "fail_replies"
    /\ status' = End(UnfinishedIn(Replies))
    /\ todo' = IF Variant = "end_before_startup_discard"
                 THEN [todo EXCEPT ![w] = @ \cup UnfinishedIn(Replies)] ELSE todo
    /\ pc' = [pc EXCEPT ![w] = IF Variant = "end_before_startup_discard"
                                 THEN "discard" ELSE "idle"]
    /\ UNCHANGED <<agent, clone, vm, current>>

------------------------------------------------------------------------------
\* The loop in run_worker, and core/worker/run_process.py: execute_run

\* RunStore.start_next_run
StartNextRun(w, r) ==
    /\ pc[w] = "idle"
    /\ status[r] = "pending"
    /\ status' = [status EXCEPT ![r] = "running"]
    /\ current' = [current EXCEPT ![w] = r]
    /\ pc' = [pc EXCEPT ![w] = "spawn"]
    /\ UNCHANGED <<agent, clone, vm, todo>>

\* subprocess.Popen
StartProcess(w) ==
    /\ pc[w] = "spawn"
    /\ agent' = [agent EXCEPT ![current[w]] = "working"]
    /\ pc' = [pc EXCEPT ![w] = "watch"]
    /\ UNCHANGED <<status, clone, vm, todo, current>>

\* _is_cancelling
SeeCancel(w) ==
    /\ pc[w] = "watch"
    /\ status[current[w]] = "cancelling"
    /\ pc' = [pc EXCEPT ![w] = "kill"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

\* The deadline in execute_run, which ends the loop like a cancel
SeeTimeout(w) ==
    /\ pc[w] = "watch"
    /\ pc' = [pc EXCEPT ![w] = "kill"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

\* _kill, which also kills the clone, since it's in the same process group. Keeps the
\* exit code if the process has just exited.
KillRun(w) ==
    /\ pc[w] = "kill"
    /\ agent' = [agent EXCEPT ![current[w]] = IF @ \in Alive THEN "crashed" ELSE @]
    /\ KillClones({current[w]})
    /\ pc' = [pc EXCEPT ![w] = "exited"]
    /\ UNCHANGED <<status, todo, current>>

\* process.poll or process.wait. It doesn't kill the rest of the process group.
SeeExit(w) ==
    /\ pc[w] = "watch"
    /\ agent[current[w]] \in {"exited", "crashed"}
    /\ pc' = [pc EXCEPT ![w] = "exited"]
    /\ UNCHANGED <<status, agent, clone, vm, todo, current>>

DiscardCurrent(w) ==
    vm' = IF agent[current[w]] = "crashed" /\ Variant # "no_discard_after_exit"
            THEN [vm EXCEPT ![current[w]] = FALSE] ELSE vm

\* discard_sandbox, if the exit code isn't 0
DiscardAfterExit(w) ==
    /\ pc[w] = "exited"
    /\ IF Variant = "end_before_discard"
         THEN status' = End(UnfinishedIn(Runs)) /\ UNCHANGED vm
         ELSE DiscardCurrent(w) /\ UNCHANGED status
    /\ pc' = [pc EXCEPT ![w] = "end_run"]
    /\ UNCHANGED <<agent, clone, todo, current>>

\* RunStore.end_interrupted_runs
EndRun(w) ==
    /\ pc[w] = "end_run"
    /\ IF Variant = "end_before_discard"
         THEN DiscardCurrent(w) /\ UNCHANGED status
         ELSE status' = End(UnfinishedIn(Runs)) /\ UNCHANGED vm
    /\ current' = [current EXCEPT ![w] = None]
    /\ pc' = [pc EXCEPT ![w] = "idle"]
    /\ UNCHANGED <<agent, clone, todo>>

\* core/chats/replies.py: run_chats, which has its own thread and does one reply at a time.
\* ChatStore.claim_reply.
ClaimReply(w, c) ==
    /\ pc[w] \in Loop
    /\ status[c] = "pending"
    /\ \A other \in Replies : agent[other] \notin Alive
    /\ status' = [status EXCEPT ![c] = "running"]
    /\ agent' = [agent EXCEPT ![c] = "working"]
    /\ UNCHANGED <<clone, vm, pc, todo, current>>

------------------------------------------------------------------------------
\* core/agent: ensure_sandbox, Agent._context, do_run and run_reply.
\* ensure_sandbox and the end of Agent._context share context.sandbox_lock, so a sandbox
\* isn't stopped while it's being created, and context.closed stops a later tool call
\* from creating one.

StartClone(j) ==
    /\ \/ agent[j] = "working"
       \* A tool call still running after the agent stopped
       \/ Variant = "create_after_close" /\ agent[j] = "stopped" /\ ~clone[j] /\ ~vm[j]
    /\ agent' = [agent EXCEPT ![j] = IF @ = "working" THEN "creating" ELSE @]
    /\ clone' = [clone EXCEPT ![j] = TRUE]
    /\ UNCHANGED <<status, vm, pc, todo, current>>

\* The agent may already have died (see LateCommand)
FinishClone(j) ==
    /\ clone[j]
    /\ clone' = [clone EXCEPT ![j] = FALSE]
    /\ vm' = [vm EXCEPT ![j] = TRUE]
    /\ agent' = [agent EXCEPT ![j] = IF @ = "creating" THEN "using" ELSE @]
    /\ UNCHANGED <<status, pc, todo, current>>

\* The end of Agent._context: LimaSandboxProvider.stop, if there's a sandbox. It runs
\* `limactl delete --force` even if `limactl stop` fails. Agent._context ignores the error.
StopSandbox(j) ==
    /\ agent[j] \in {"working", "using"} \cup
         (IF Variant = "stop_while_creating" THEN {"creating"} ELSE {})
    /\ IF Variant = "save_before_stop"
         THEN /\ status' = IF status[j] \in Unfinished
                             THEN [status EXCEPT ![j] = "ended"] ELSE status
              /\ UNCHANGED vm
         ELSE /\ \/ vm' = [vm EXCEPT ![j] = FALSE]
                 \/ Variant = "no_delete_if_stop_fails" /\ UNCHANGED vm
              /\ UNCHANGED status
    /\ agent' = [agent EXCEPT ![j] = "stopped"]
    /\ UNCHANGED <<clone, pc, todo, current>>

\* finish_run (which skips ended runs), or finish_reply or fail_reply
SaveResult(j) ==
    /\ agent[j] = "stopped"
    /\ IF Variant = "save_before_stop"
         THEN vm' = [vm EXCEPT ![j] = FALSE] /\ UNCHANGED status
         ELSE /\ status' = IF status[j] \in Unfinished
                             THEN [status EXCEPT ![j] = "ended"] ELSE status
              /\ UNCHANGED vm
    /\ agent' = [agent EXCEPT ![j] = IF j \in Runs THEN "saved" ELSE "exited"]
    /\ UNCHANGED <<clone, pc, todo, current>>

ExitRun(r) ==
    /\ agent[r] = "saved"
    /\ agent' = [agent EXCEPT ![r] = "exited"]
    /\ UNCHANGED <<status, clone, vm, pc, todo, current>>

------------------------------------------------------------------------------
\* Crashes. They also cover a normal stop, which is the same as a crash while idle or,
\* since run_worker hasn't set its signal handlers yet, at startup.

StopWorker(w) ==
    /\ pc[w] # "off"
    /\ pc' = [pc EXCEPT ![w] = "off"]
    /\ todo' = [todo EXCEPT ![w] = {}]
    /\ current' = [current EXCEPT ![w] = None]
    \* Its chat thread stops too. A run's process is separate (see StdinClosed).
    /\ LET lost == IF pc[w] \in Loop THEN {c \in Replies : agent[c] \in Alive} ELSE {} IN
         /\ agent' = [j \in Jobs |-> IF j \in lost THEN "crashed" ELSE agent[j]]
         /\ IF LateCommand THEN UNCHANGED <<clone, vm>> ELSE KillClones(lost)
    /\ UNCHANGED status

\* sidecar.py: _watch_stdin and _kill_group
StdinClosed(r) ==
    /\ agent[r] \in Alive
    /\ \A w \in Workers : current[w] # r
    /\ agent' = [agent EXCEPT ![r] = "crashed"]
    /\ KillClones({r})
    /\ UNCHANGED <<status, pc, todo, current>>

\* Such as when it runs out of memory. Only the process itself stops.
CrashRun(r) ==
    /\ agent[r] \in Alive
    /\ agent' = [agent EXCEPT ![r] = "crashed"]
    /\ IF LateCommand THEN UNCHANGED <<clone, vm>> ELSE KillClones({r})
    /\ UNCHANGED <<status, pc, todo, current>>

------------------------------------------------------------------------------
\* The user, through the API: core/tasks/store.py and core/chats/store.py. A retry is like another run.

\* TaskStore.cancel_task and ChatStore.cancel_reply. A cancelling reply stops at the
\* agent's next step, which is StopSandbox, then ChatStore.cancel_running_reply (SaveResult).
Cancel(j) ==
    /\ status[j] \in {"pending", "running"}
    /\ status' = [status EXCEPT ![j] = IF @ = "pending" THEN "ended" ELSE "cancelling"]
    /\ UNCHANGED <<agent, clone, vm, pc, todo, current>>

\* TaskStore.delete_task and ChatStore.delete_chat
Delete(j) ==
    /\ status[j] \in {"pending", "ended"} \cup (IF Variant = "delete_running" THEN {"running"} ELSE {})
    /\ status' = [status EXCEPT ![j] = "deleted"]
    /\ UNCHANGED <<agent, clone, vm, pc, todo, current>>

\* core/sandbox/cleanup.py: Sandbox.delete, which the user can run at any time, without the
\* lock. It doesn't write to the DB. Its checks were made earlier, and only make it delete
\* less, so they're left out.
CleanUpSandbox(j) ==
    /\ vm[j]
    /\ vm' = [vm EXCEPT ![j] = FALSE]
    /\ UNCHANGED <<status, agent, clone, pc, todo, current>>

Next ==
    \/ \E w \in Workers : StartWorker(w)
    \/ \E w \in Workers : TakeLock(w)
    \/ \E w \in Workers : ListUnfinishedRuns(w)
    \/ \E w \in Workers : ListRunningReplies(w)
    \/ \E w \in Workers : EndInterruptedRuns(w)
    \/ \E w \in Workers : FailRunningReplies(w)
    \/ \E w \in Workers, j \in Jobs : DiscardInterrupted(w, j)
    \/ \E w \in Workers : FinishDiscarding(w)
    \/ \E w \in Workers, r \in Runs : StartNextRun(w, r)
    \/ \E w \in Workers : StartProcess(w)
    \/ \E w \in Workers : SeeCancel(w)
    \/ \E w \in Workers : SeeTimeout(w)
    \/ \E w \in Workers : KillRun(w)
    \/ \E w \in Workers : SeeExit(w)
    \/ \E w \in Workers : DiscardAfterExit(w)
    \/ \E w \in Workers : EndRun(w)
    \/ \E w \in Workers, c \in Replies : ClaimReply(w, c)
    \/ \E w \in Workers : StopWorker(w)
    \/ \E j \in Jobs : StartClone(j)
    \/ \E j \in Jobs : FinishClone(j)
    \/ \E j \in Jobs : StopSandbox(j)
    \/ \E j \in Jobs : SaveResult(j)
    \/ \E r \in Runs : ExitRun(r)
    \/ \E r \in Runs : StdinClosed(r)
    \/ \E r \in Runs : CrashRun(r)
    \/ \E j \in Jobs : Cancel(j)
    \/ \E j \in Jobs : Delete(j)
    \/ \E j \in Jobs : CleanUpSandbox(j)

Spec == Init /\ [][Next]_vars
=============================================================================
