#!/bin/bash
#
# Runs a batch of experiments without visualization and appends one line
# per run to a results file.
#
# Usage:
#   ./sweep.sh METHOD "PARAM VALUES" "ROBOTS" "SEEDS" RESULTS_FILE
#
# METHOD is orca or cbf. The parameter values are tau for orca, gamma for cbf.
#
# Examples:
#   ./sweep.sh orca "0.5 1 2 5 10" "8 16" "1 2 3" results_orca.tsv
#   ./sweep.sh cbf  "0.1 0.3 1 3 10" "8 16" "1 2 3" results_cbf.tsv
#
# hw9.bzz is compiled first, so the runs use your latest version of it.
# Experiments run in parallel: set JOBS to change how many at a time
# (default: 4), e.g.:
#   JOBS=8 ./sweep.sh orca "1 2" "16" "1 2 3" results.tsv
#
# Each run stops when all the robots have arrived, or after LENGTH seconds of
# simulated time (default: 200).
#

set -e

if [ $# -ne 5 ]; then
   sed -n '3,22p' "$0" | sed 's/^# \{0,1\}//'
   exit 1
fi

METHOD=$1
PARAMS=$2
ROBOTS=$3
SEEDS=$4
RESULTS=$5
JOBS=${JOBS:-4}
LENGTH=${LENGTH:-200}

if [ "$METHOD" != "orca" ] && [ "$METHOD" != "cbf" ]; then
   echo "METHOD must be orca or cbf" >&2
   exit 1
fi

# Work from the folder of this script
cd "$(dirname "$0")"
if [ ! -e build/libhw9.so ] && [ ! -e build/libhw9.dylib ]; then
   echo "build/libhw9 not found: compile the code first (see the handout)" >&2
   exit 1
fi

# Absolute path of the results file
case "$RESULTS" in
   /*) ;;
   *) RESULTS="$(pwd)/$RESULTS" ;;
esac

# Compile the Buzz script
bzzc hw9.bzz

# Make one .argos file per run
RUNDIR=$(mktemp -d "${TMPDIR:-/tmp}/hw9_sweep.XXXXXX")
trap 'rm -rf "$RUNDIR"' EXIT
NRUNS=0
for N in $ROBOTS; do
   for P in $PARAMS; do
      for SEED in $SEEDS; do
         if [ "$METHOD" = "orca" ]; then PARAM_ATTR="tau"; else PARAM_ATTR="gamma"; fi
         sed -e "s/length=\"[^\"]*\"/length=\"$LENGTH\"/" \
             -e "s/random_seed=\"[^\"]*\"/random_seed=\"$SEED\"/" \
             -e "s/method=\"[^\"]*\"/method=\"$METHOD\"/" \
             -e "s/ $PARAM_ATTR=\"[^\"]*\"/ $PARAM_ATTR=\"$P\"/" \
             -e "s/robots=\"[^\"]*\"/robots=\"$N\"/" \
             -e "s/log=\"[^\"]*\"/log=\"\"/" \
             -e "s/trajectories=\"[^\"]*\"/trajectories=\"\"/" \
             -e "s#summary=\"[^\"]*\"#summary=\"$RESULTS\"#" \
             -e "s#bytecode_file=\"[^\"]*\"#bytecode_file=\"$(pwd)/hw9.bo\"#" \
             -e "s#debug_file=\"[^\"]*\"#debug_file=\"$(pwd)/hw9.bdb\"#" \
             -e "s#library=\"build/libhw9\"#library=\"$(pwd)/build/libhw9\"#g" \
             hw9.argos > "$RUNDIR/run_${METHOD}_${N}_${P}_${SEED}.argos"
         NRUNS=$((NRUNS + 1))
      done
   done
done

echo "Running $NRUNS experiments, $JOBS at a time..."
ls "$RUNDIR"/*.argos | xargs -P "$JOBS" -I{} sh -c 'argos3 -z -n -c "{}" 2>&1 | grep "\[HW9\]" || echo "FAILED: {}"'
echo "Done. Results appended to $RESULTS"
