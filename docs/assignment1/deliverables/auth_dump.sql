--
-- PostgreSQL database dump
--

\restrict 9EpBjsrzjncrhjfSIvKcEaNYSbZgiAHccyex9YvtREFqzpLOzcrtr9MIJg3JgGc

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
437572c5-23fc-4c60-b6d7-7747636a8cfd	admin	784dc2a03a9e7451c4434ed418f2e77d$01d19a86cb89c00274d37de3905426b391f522a1d79754d055271ba65200eeaf	ADMIN
a1135b27-f69d-475f-834c-a481f1cc1b8a	user1	277ac83ba1369887fc28a06e1dd524c1$dcd088b0179aa0e25e3d8537282c9ebe1907e4bbc50e191e20d15021d2321c35	CLIENT
0580d953-07a3-4d70-b627-a7c749812cfc	user2	f81bc3cf3e6fac096a5fc07893b8590a$594fb5a1a9e9f15130842614594d25f916a726243009a15def654c74320b98bd	CLIENT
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

\unrestrict 9EpBjsrzjncrhjfSIvKcEaNYSbZgiAHccyex9YvtREFqzpLOzcrtr9MIJg3JgGc

