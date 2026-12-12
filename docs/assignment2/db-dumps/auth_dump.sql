--
-- PostgreSQL database dump
--

\restrict yzttb9f4yapVpXYf0r9W7TQNbJb5XXFElvwg8MPlARSvdwouvMCFYTYUPgBFHLV

-- Dumped from database version 16.15
-- Dumped by pg_dump version 16.15

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: userrole; Type: TYPE; Schema: public; Owner: postgres
--

CREATE TYPE public.userrole AS ENUM (
    'ADMIN',
    'CLIENT'
);


ALTER TYPE public.userrole OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: credentials; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.credentials (
    id uuid NOT NULL,
    username character varying(50) NOT NULL,
    password_hash character varying(255) NOT NULL,
    role public.userrole NOT NULL
);


ALTER TABLE public.credentials OWNER TO postgres;

--
-- Data for Name: credentials; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.credentials (id, username, password_hash, role) FROM stdin;
6d35cd53-fd4d-488c-9ac5-34aba2407ca1	admin	a456f7820e3140a6ef040d09b953347b$ef87f5a17ce9c451b680c093de81e22ad63d2f183e9317bb3ae52c7f931715f9	ADMIN
f05fa9b1-9c86-46ce-b539-67b70af45fa1	client	fdda2993ff6178087c0b290b8c1cd438$0c2aa9f73b0c5404f712650d5d15c05392e7126c7a368ed238ab27c238b1dbaa	CLIENT
385c1cb4-9d04-4202-b6ae-8f9121c97975	clientt	8c729cae15504a7dc8365fa01884736b$441b5d1f0eda3407ba074f2ebb6282c4e9b9578a6814e57d4514fdda2904f1fe	CLIENT
\.


--
-- Name: credentials credentials_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.credentials
    ADD CONSTRAINT credentials_pkey PRIMARY KEY (id);


--
-- Name: ix_credentials_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_credentials_username ON public.credentials USING btree (username);


--
-- PostgreSQL database dump complete
--

\unrestrict yzttb9f4yapVpXYf0r9W7TQNbJb5XXFElvwg8MPlARSvdwouvMCFYTYUPgBFHLV

