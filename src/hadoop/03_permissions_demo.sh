#!/usr/bin/env bash
# Restricted access on HDFS. The last command is SUPPOSED to be denied.
set -uo pipefail
B=/user/$USER/brt; sudo id analyst >/dev/null 2>&1 || sudo useradd -m analyst
hdfs dfs -chmod 755 /user/$USER $B $B/data; hdfs dfs -chmod -R 700 $B/data/raw; hdfs dfs -chmod -R 750 $B/data/processed
hdfs dfs -setfacl -R -m user:analyst:r-x $B/data/processed; hdfs dfs -getfacl $B/data/processed
echo "allowed:"; HADOOP_USER_NAME=analyst hdfs dfs -ls $B/data/processed | head -3
echo "denied:";  HADOOP_USER_NAME=analyst hdfs dfs -ls $B/data/raw && echo "UNEXPECTED: access was allowed"
