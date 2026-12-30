#!/bin/bash
# Choose the primary private LAN. Never publish on all interfaces.
select_lan() {
  local dev cidr choice default i prefix a b c d ipnum mask network
  default=$(ip -4 route show default | awk 'NR==1{for(i=1;i<NF;i++)if($i=="dev")print $(i+1)}')
  local -a addrs=()
  while read -r dev cidr; do
    [[ $dev =~ ^(docker|br-|veth|virbr|cni|lo$) ]] && continue
    [[ $cidr =~ ^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.) ]] || continue
    if [[ ${dev%%@*} == "$default" && ${#addrs[@]} -gt 0 ]]; then addrs=("$cidr" "${addrs[@]}"); else addrs+=("$cidr"); fi
  done < <(ip -o -4 addr show scope global | awk '{print $2,$4}')
  (( ${#addrs[@]} )) || fail 'No private IPv4 network found. Check the server network.'
  choice=1
  if [[ -n $address ]]; then
    choice=0
    for i in "${!addrs[@]}"; do
      if [[ ${addrs[i]%/*} == "$address" ]]; then choice=$((i+1)); fi
    done
  elif (( ${#addrs[@]} > 1 )); then
    echo 'Choose the address other computers can reach.'
    for i in "${!addrs[@]}"; do echo "$((i+1)). ${addrs[i]%/*}"; done
    [[ -t 0 ]] || fail 'Specify --address followed by the server IP.'
    read -r -p 'Address number [1]: ' choice
    choice=${choice:-1}
  fi
  [[ $choice =~ ^[1-9][0-9]{0,3}$ ]] && (( choice <= ${#addrs[@]} )) || fail 'Invalid server address'
  cidr=${addrs[choice-1]}
  address=${cidr%/*}
  prefix=${cidr#*/}
  if [[ -z $clients ]]; then
    IFS=. read -r a b c d <<<"$address"
    ipnum=$((a<<24 | b<<16 | c<<8 | d))
    mask=$((0xffffffff << (32-prefix)))
    network=$((ipnum & mask))
    printf -v clients '%d.%d.%d.%d/%d' $((network>>24&255)) $((network>>16&255)) $((network>>8&255)) $((network&255)) "$prefix"
  fi
  echo "Server address $address. Allowed client network $clients."
}
