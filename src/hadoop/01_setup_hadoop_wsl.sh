#!/usr/bin/env bash
# Ubuntu 22.04 / WSL. Single-node HDFS, Hadoop 3.4.1, OpenJDK 11. NOT RUN in the build environment (Apache's download host was blocked there).
set -euo pipefail
sudo apt-get update && sudo apt-get install -y openjdk-11-jdk-headless openssh-server wget
sudo service ssh start; [ -f ~/.ssh/id_ed25519 ] || ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519
grep -qf ~/.ssh/id_ed25519.pub ~/.ssh/authorized_keys 2>/dev/null || cat ~/.ssh/id_ed25519.pub >> ~/.ssh/authorized_keys; chmod 600 ~/.ssh/authorized_keys
cd ~; F=hadoop-3.4.1.tar.gz; U=https://archive.apache.org/dist/hadoop/common/hadoop-3.4.1
[ -d ~/hadoop-3.4.1 ] || { wget -c $U/$F; wget -qO $F.sha512 $U/$F.sha512; [ "$(sha512sum $F | cut -d' ' -f1)" = "$(grep -oiE '[0-9a-f]{128}' $F.sha512 | tr 'A-F' 'a-f')" ] || { echo "checksum mismatch"; exit 1; }; tar xzf $F; }
grep -q HADOOP_HOME ~/.bashrc || cat >> ~/.bashrc <<'B'
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64
export HADOOP_HOME=$HOME/hadoop-3.4.1
export PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin
B
export JAVA_HOME=/usr/lib/jvm/java-11-openjdk-amd64 HADOOP_HOME=$HOME/hadoop-3.4.1; C=$HADOOP_HOME/etc/hadoop
grep -q "^export JAVA_HOME" $C/hadoop-env.sh || echo "export JAVA_HOME=$JAVA_HOME" >> $C/hadoop-env.sh
cat > $C/core-site.xml <<'X'
<configuration><property><name>fs.defaultFS</name><value>hdfs://localhost:9000</value></property></configuration>
X
cat > $C/hdfs-site.xml <<X
<configuration><property><name>dfs.replication</name><value>1</value></property><property><name>dfs.permissions.enabled</name><value>true</value></property><property><name>dfs.namenode.acls.enabled</name><value>true</value></property>
<property><name>dfs.namenode.name.dir</name><value>file://$HOME/hdfs/name</value></property><property><name>dfs.datanode.data.dir</name><value>file://$HOME/hdfs/data</value></property></configuration>
X
[ -d ~/hdfs/name/current ] || $HADOOP_HOME/bin/hdfs namenode -format -nonInteractive
$HADOOP_HOME/sbin/start-dfs.sh; $HADOOP_HOME/bin/hdfs dfsadmin -report | head -20
