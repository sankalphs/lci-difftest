let sizes =
      ./sizes.dhall
        sha256:d94ee8537a21c928a376607a641bbdd181585888151e455af538ba918776d7a8

let Service = { name : Text, replicas : Natural }

let mk = \(name : Text) -> \(replicas : Natural) -> { name, replicas } : Service

let double = \(s : Service) -> s // { replicas = s.replicas * 2 }

let example = assert : (double (mk "x" 2)).replicas === 4

in  [ mk "web" sizes.large, mk "worker" sizes.small, double (mk "db" 1) ]
