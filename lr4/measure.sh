#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
  sync|blocking|async) export SEARCH_MODULE="search_$1" ;;
  *) echo "Команда: bash measure.sh sync|blocking|async"; exit 2 ;;
esac

mkdir -p results
: > "results/$1.tsv"
for mode in 1 10 40 80 open; do
  # Новый контейнер поиска на каждый режим, чтобы не переносить очередь.
  docker compose up -d --force-recreate --no-deps --wait search
  if [[ "$mode" == open ]]; then
    args=(--rate 5)
    label='λ=5'
  else
    args=(--closed "$mode")
    label="C=$mode"
  fi
  logfile="results/$1-$mode.txt"
  docker compose exec -T search python bench.py "${args[@]}" | tee "$logfile"
  awk -v version="$1" -v mode="$label" 'BEGIN {OFS="\t"}
    $1=="/search" {rps=$3; p50=$4; p95=$5; p99=$6; max=$7; err=$8}
    $1=="/health" {print version, mode, rps, p50, p95, p99, max, err, $5}
  ' "$logfile" >> "results/$1.tsv"
done

{
  printf 'Версия\tРежим\tЗапр./с\tp50, мс\tp95, мс\tp99, мс\tМакс., мс\tОшибки, %%\t/health p95, мс\n'
  for version in sync blocking async; do
    if [[ -f "results/$version.tsv" ]]; then
      cat "results/$version.tsv"
    fi
  done
} > results/table-3.tsv
