--
-- PostgreSQL database dump
--

\restrict s5tXDGWNNuTtHfGMaRsJIAifb1emoItDWHTg8hm9CvvpLiZerqQV5aQPyg10kLU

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

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: devices; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.devices (
    id uuid NOT NULL,
    name character varying NOT NULL,
    description character varying,
    manufacturer character varying,
    address character varying,
    max_consumption double precision NOT NULL,
    user_id uuid
);


ALTER TABLE public.devices OWNER TO postgres;

--
-- Name: users_replica; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users_replica (
    id uuid NOT NULL,
    username character varying(50) NOT NULL
);


ALTER TABLE public.users_replica OWNER TO postgres;

--
-- Data for Name: devices; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.devices (id, name, description, manufacturer, address, max_consumption, user_id) FROM stdin;
7460dfd4-f98b-4f19-b1e6-b1c7c07e0680	d	\N	\N	adtn	25	f05fa9b1-9c86-46ce-b539-67b70af45fa1
57058be5-e859-4023-846e-d0b6bfba1f61	dd	\N	\N	adsf	10	f05fa9b1-9c86-46ce-b539-67b70af45fa1
3c10ee42-865f-4e1b-8d99-0fce0e2e9780	dd	\N	\N	adtn	15	385c1cb4-9d04-4202-b6ae-8f9121c97975
b8bb8a9e-d3f6-4f5a-8024-3e46ef591708	dddd	\N	\N	arh	20	385c1cb4-9d04-4202-b6ae-8f9121c97975
\.


--
-- Data for Name: users_replica; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users_replica (id, username) FROM stdin;
6d35cd53-fd4d-488c-9ac5-34aba2407ca1	admin
f05fa9b1-9c86-46ce-b539-67b70af45fa1	client
385c1cb4-9d04-4202-b6ae-8f9121c97975	clientt
\.


--
-- Name: devices devices_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_pkey PRIMARY KEY (id);


--
-- Name: users_replica users_replica_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users_replica
    ADD CONSTRAINT users_replica_pkey PRIMARY KEY (id);


--
-- Name: ix_devices_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_devices_user_id ON public.devices USING btree (user_id);


--
-- Name: devices devices_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users_replica(id) ON DELETE SET NULL;


--
-- PostgreSQL database dump complete
--

\unrestrict s5tXDGWNNuTtHfGMaRsJIAifb1emoItDWHTg8hm9CvvpLiZerqQV5aQPyg10kLU

