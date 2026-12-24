--liquibase formatted sql
--changeset a:1
create table a (id int);
--changeset a:2
alter table a add n varchar(9);
