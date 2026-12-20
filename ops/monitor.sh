set -euo pipefail
mkdir -p evidence
for pass in 1 2; do
  ansible-playbook -i ansible/inventory.ini ansible/install_monitoring.yml | tee "evidence/ansible-$pass.txt"
done
test "$(grep -Ec 'changed=0 +unreachable=0 +failed=0' evidence/ansible-2.txt)" = 3
