create table if not exists u(id integer primary key, name text unique not null);
create table if not exists o(id integer primary key, u int not null references u(id), cents int, at text);
