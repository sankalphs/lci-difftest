package deploy

#Deploy: {
	name!:     =~"^[a-z]+$"
	port!:     >1024 & <65536
	replicas!: int & >=1 & <=#max
	image!:    string & !~":latest$"
	limits!: [string]: string
	commit!: =~"^[0-9a-f]{7}$"
}
