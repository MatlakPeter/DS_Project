--
-- PostgreSQL database dump
--

\restrict 6ArDV4vds8WVNMg094KlGycR6aJwNPLXaJSLdSWDBhe7Ob1PfqPaA3ofKlLevLh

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
-- Data for Name: devices; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.devices (id, name, description, manufacturer, address, max_consumption, user_id) FROM stdin;
ec871302-bec5-4965-aba7-7e3e6562d783	Meter A	\N	\N	Str. Teilor	15.5	\N
\.


--
-- Name: devices devices_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.devices
    ADD CONSTRAINT devices_pkey PRIMARY KEY (id);


--
-- Name: ix_devices_user_id; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX ix_devices_user_id ON public.devices USING btree (user_id);


--
-- PostgreSQL database dump complete
--

\unrestrict 6ArDV4vds8WVNMg094KlGycR6aJwNPLXaJSLdSWDBhe7Ob1PfqPaA3ofKlLevLh

