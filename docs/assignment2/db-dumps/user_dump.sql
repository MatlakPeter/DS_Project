--
-- PostgreSQL database dump
--

\restrict 6Bdx7vja1ZmY49PvSjZt0kayuTqCAKpOPr19sKRZaEb6o2wUoa2zjizWqsGDpGx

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
-- Name: users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    username character varying(50) NOT NULL,
    name character varying(100) NOT NULL,
    email character varying(100),
    address character varying(255),
    role public.userrole NOT NULL
);


ALTER TABLE public.users OWNER TO postgres;

--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users (id, username, name, email, address, role) FROM stdin;
6d35cd53-fd4d-488c-9ac5-34aba2407ca1	admin	Admin	john@example.com	Str. Memorandumului 28, Cluj-Napoca	ADMIN
f05fa9b1-9c86-46ce-b539-67b70af45fa1	client	client	\N	\N	CLIENT
385c1cb4-9d04-4202-b6ae-8f9121c97975	clientt	clientt	\N	\N	CLIENT
\.


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: ix_users_username; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX ix_users_username ON public.users USING btree (username);


--
-- PostgreSQL database dump complete
--

\unrestrict 6Bdx7vja1ZmY49PvSjZt0kayuTqCAKpOPr19sKRZaEb6o2wUoa2zjizWqsGDpGx

