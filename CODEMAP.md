# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 16.883 Zeilen · APP_VERSION 5.71
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():192
- L200 Tasarım sabitleri
- L249 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():254 · _light_fig():266 · _time_x():280 · _smooth_pan():298 · _no_overlap():318 · plot():354 · picked_x():369 · table():384 · button():388 · toggle():392 · lmap():419 · H():424 · _ai_cap_add():442
- L455 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():461 · _qp():516 · _pl_v514():540 · _profile_of_session():558 · _profile_load():589 · _save_state():629 · link():724 · _consume():730 · anchor():751 · reorder_merge():759 · apply_move():771 · move_item():792
- L854 Biçim yardımcıları: safe_url():856 · esc():861 · tr():866 · pct():876 · chg():886 · ext_html():897 · ext_text():903 · ext_row():908 · px_when():913 · pdec():927 · money():937 · big():945 · col():958 · _av_ini():965 · avatar():970 · svg_spark():994 · src_chip():1009 · badge():1017 · seg():1021 · step_head():1046
- L1052 Stil
- L2191 Grafikler: _layout():2193 · _rangebreaks():2203 · _draws_v571():2236 · handle_chart_event():2252 · apply_pending_tf():2280 · render_big_chart():2289 · candle_label():2319 · price_chart():2327 · compute_tech():2360 · gauge():2386 · pivots():2401
- L2410 Üst bar + arama: render_search():2440 · theme_vars():2568 · theme_css():2582 · panel():2600 · notes_body():2606 · _notify_save():2638 · notify_settings():2653 · notify_pull():2743 · _pulse_live_impl():2780 · _tail_open():2802 · _chart_tail_body():2817 · account_body():2840 · render_sidebar():2891 · _ibkr_card():2923 · render_header():2965 · health_panel():2991
- L3008 BÖLÜM: PİYASALAR: range_controls():3010 · period_stats():3025
- L3040 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3046 · _est_snapshot():3053 · earnings_card():3061 · _ecal_item():3164 · _ecal_slot():3195 · render_earnings_week():3207 · _next_earn_txt():3274 · render_chart_panel():3288 · grade_color():3378 · _grade_cached():3392 · _toggle_ind():3396 · render_tech():3401 · render_sr():3510 · news_link():3543 · news_rows():3552
- L3575 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3577 · list_event():3593 · _wl_set():3604 · watch_list_ui():3613 · _wl_resolve():3650 · _wl_pick():3673 · _wl_label():3689 · render_watchlist_compact():3694 · squarify():3744 · html_treemap():3787 · heat_color():3809 · render_sector_block():3814 · render_sector_map():3832 · _mv_cap_txt():3866 · _ipo_clean():3876 · _ipo_watch():3903 · render_movers():3920 · _toggle_wc():4005 · _world_clock_body():4010 · render_world_clock_block():4030 · _macro_fallback():4051 · _macro_section():4069 · _econ_section():4111 · _econ_mp():4134 · _econ_render():4141 · _econ_poll_impl():4158 · render_piyasalar():4182
- L4262 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4264 · value_bundle():4321 · _pe_hist():4443 · _eps_last_chain():4464 · vp_state():4514 · vp_kwargs():4595 · build_path():4625 · _vg_changed():4638 · _vg_reset():4654 · render_basis():4664 · value_cfg():4700 · _model_kwargs():4809 · fin_bar_chart():4813 · rgba():4831 · _clean():4839 · bar_fig():4843 · line_fig():4874 · eps_proj_fig():4894 · _scatter_pts():4924 · _label_slots():4937 · peer_scatter():4989 · fair_path_chart():5054 · quarter_bar_fig():5144 · _src_badge():5181 · render_quarters():5193 · _cell():5301 · _nm():5323 · _vmark():5328 · render_value():5339 · _vgrid_k():5407 · _vname_html():5413 · _brand_color():5425 · _full_name():5441 · render_value_head():5453 · _qv():5549
- L5561 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5572 · quarters_fig():5578 · _fy_tag():5632 · render_fund_quarters():5637 · _quarter_table():5696 · render_analyst_panel():5754 · _an_rating():5780 · _an_gauge():5788 · _an_chip():5812 · _an_cards():5819
- L5929 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5960 · _fd_close():5964 · _fd_year_cb():5974 · _fd_cat_cb():5984 · _fd_chg():5990 · fd_fig():6002 · render_fund_drill():6049 · render_value_fundamentals():6199 · _sc_chg():6274 · _fund_rest():6280 · fmt_count():6346 · _fy_label():6359 · render_revenue_mix():6366
- L6462 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6467 · _ms():6480 · _rnd():6488 · render_lt_semis():6496 · _si_options():6525 · _si_label():6535 · _si_fmt_sh():6540 · si_data():6548 · render_lt_short():6576 · render_lt_vix():6639 · _quote_box():6653 · render_lt_quote():6661 · render_longterm():6671
- L6740 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6743 · get_regime():6756 · _flt_reset():6767 · cond_editor():6776 · render_filter_editor():6801
- L6832 kayıtlı filtreler: flt_snapshot():6833 · apply_pending_filter():6840 · render_saved_filters():6860 · _seed_journal():6921 · opp_chart():6934
- L6954 YAPAY ZEKA TRADE FIRSATLARI: _pl():6974 · _plf():6978 · st_overlay():6983 · _bar_date():7065 · render_flow_box():7072 · _sbar():7149 · render_market_pulse():7155 · render_sentiment_box():7228 · _pulse_section():7338 · strat_legend():7348 · render_st_focus():7370 · state_style():7448
- L7466 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7573 · bt26_session():7585 · bt26_counts():7595 · bt26_count_line():7604 · bt26_tag():7616 · bt26_detail_html():7626 · render_bt_lessons():7645
- L7703 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7704 · run_ai_scan():7711 · run_strat_scan():7789 · run_ichi_scan():7826 · ai_chart():7862 · push_notes():7889 · strat_steps_html():7932 · conf_checks_html():7943 · render_ai_opps():7968 · _live_pc():8165 · _side_chip():8173 · _side_cell():8184 · render_ai_detail():8189
- L8293 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8304 · toast_later():8309 · flush_toasts():8314 · orders_check():8319 · _demo_sig():8335 · _orders_live_impl():8344 · demo_state():8371 · demo_resolve():8381 · demo_order():8401 · demo_limit():8454 · _log_col():8466 · _demo_actions():8472 · alloc_html():8538 · bot_profit_fig():8555 · _bot_when():8579 · _bots_body():8586 · render_bots_section():8731 · render_demo():8743 · px_step():8753 · result_line():8767 · sltp_inputs():8778 · _next_tp():8838 · orders_editor():8844 · _acct_opt():8890 · _demo_acc_cb():8894 · render_demo_accounts():8901 · _demo_create_form():8929 · _demo_manage():8956 · rc_resolve():9029 · rc_options():9048 · _san():9057 · _is_frac():9061 · risk_size():9066 · render_risk_calc():9089 · breach_html():9206 · _guard_keys():9222 · _guard_cb():9227 · pl_b():9240 · render_risk_panel():9253 · render_pending():9342 · _render_demo_body():9418
- L9772 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9778 · div_settings_ui():9789 · div_guide_html():9844 · div_breakdown_html():9861 · _yf_period():9896
- L9902 Pair Lab: pl_cfg():9909 · pl_pairs():9916 · run_pair_lab():9929 · run_pair_detail():9956 · _pl_token():9968 · _pl_run_cb():9972 · _pl_to_bot_cb():9979 · _pl_kpi_row():9986 · render_pair_lab():10007 · render_pair_detail():10155
- L10233 Momentum rotation: ro_cfg():10238 · ro_universe():10247 · run_rotation():10254 · _ro_to_bot_cb():10271 · render_rotation():10276 · _worker_chip():10420 · _bot_uni_txt():10432 · _bot_size_txt():10439 · _bot_extra_html():10447 · _bot_auto_name():10505 · _bot_size_box():10516 · _flt_card():10524 · render_bot_form():10539 · _bot_form_special():10639 · _bot_add():10709 · render_short():10720 · render_own_filter():10750 · render_journal():10948
- L11008 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():11013 · _bt_quick_pick():11022 · _data_token():11028 · bt_cfg():11036 · _bt_xmin():11054 · _bt_reset():11060 · _bt_load():11070 · run_backtest():11103 · _bt_custom_rules():11124 · _bt_strategy_rules():11198 · _bt_strat_cb():11310 · _ichi_preset_cb():11317 · _bt_settings():11332 · _kpi():11391 · _bt_results():11396 · render_backtest():11640
- L11678 BÖLÜM: FOREX & HABERLER: _cal_sync():11683 · _cal_set():11687 · cal_currency_picker():11693 · render_calendar():11719 · render_forex():11794
- L11928 AKIŞ
- L11931 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11947 · _eb_wave():12081 · _entry_bg():12087 · _pw_norm():12124 · _pw_hash():12128 · _pw_check_raw():12134 · _pw_check():12145 · _same():12159 · _norm_email():12163 · _rec():12167 · _users_of():12173 · auth_store():12185 · auth_load():12216 · auth_user():12225 · _auth_write():12231 · auth_upsert():12251 · auth_remove():12273 · auth_save():12280 · owner_key():12285 · _temp_password():12293 · secrets_snippet():12297 · _auth_guard():12309 · _auth_locked():12314 · _auth_fail():12325 · _client_tag():12329 · auth_valid():12339 · is_owner():12360 · _sign_in():12364 · _auth_header():12422 · _auth_msg():12429 · _set_mode():12435 · _btn_link():12442 · _mask_email():12446 · _send_code():12451 · _where_hint():12472 · render_auth():12483 · _render_reset():12618 · _mail_temp_pw():12748 · users_admin():12762 · setup_status():12814 · imprint_html():12869 · render_footer():12915
- L12953 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12958 · _vault_when():12962 · _vault_sum_txt():12970 · _vault_check():12976 · browser_vault():13011 · render_vault_prompt():13052 · storage_line_html():13087 · _fx_loader():13257
- L13276 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13339 · _ai_strat_name():13347 · _ai_bot_kb():13357 · _ai_knowledge():13372 · _ai_looking():13386 · _ai_words():13415 · _ai_screen():13428 · _ai_chips():13475 · _ai_open():13502 · _ai_toggle():13508 · _ai_close():13512 · _ai_chip_cb():13516 · ai_explain():13523 · render_ai_launcher():13617 · _ai_md():13629 · _ai_msgs_html():13648 · ai_panel():13661
- L13717 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():13809 · _sb_icon_for():13814 · _sb_g():13819 · _sb_pick():13831 · _sb_wl():13845 · _sb_si_slim():13854 · sb_bundle():13863 · _sb_intraday():13950 · _sb_theme():13967 · _sb_news_lines():13973 · _sb_spark():14005 · _sb_hero():14020 · _sb_card():14098 · _sb_title():14102 · _sb_first_sentence():14108 · _sb_short():14114 · _sb_business_points():14132 · _sb_segments():14166 · _sb_overview():14180 · rb_cur():14451 · _sb_meter():14455 · _sb_adv():14461 · _sb_fund():14507 · _sb_chart():14620 · _sb_gauge():14751 · _sb_tech():14765 · _sb_news_fig():14897 · _sb_news():14951 · _sb_ago():15115 · _sb_ts():15131 · _sb_sent():15139 · _sb_xcard():15147 · _sb_split():15225 · _sb_grok_poll():15237 · render_brief():15245 · main():15489 · _mon():15548 · vtype_choice():15555 · checks_html():15574 · cycle_fig():15586 · _eq_prices():15617 · _demo_eq_series():15631 · yield_fig():15644 · debt_fig():15708 · timing_html():15726 · fair_value_html():15765 · _divst_live():15817 · _pays_dividend():15845 · _div_card():15871 · render_value_model():15886 · _fair_parts():15939 · _value_model_tail():15990 · render_model_drivers():16027 · render_value_future():16107 · _dcf_ok():16380 · _fcf_line():16385 · _dcf_card():16405 · _value_future_tail():16453 · parse_peers():16476 · render_peer_editor():16485 · _quote_card():16525 · _is_fin():16550 · render_value_peers():16559 · render_value_cycle():16709 · render_value_quality():16828

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.71
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_equity_curve():1532 · demo_stats():1632 · demo_open_risk():1645 · guard_default():1664 · guard_cfg():1669 · guard_limit():1691 · guard_period_start():1699 · guard_status():1706 · guard_locked():1729 · guard_eval():1734 · guard_check():1762 · guard_set():1772 · pend_list():1825 · pend_syms():1829 · pend_add():1833 · pend_reserved():1889 · pend_free():1895 · pend_cancel():1900 · pend_hit():1912 · pend_check():1922 · sym_market():1993 · market_label():2006 · _fut_open():2010 · _day_hours():2024 · market_open():2036 · market_next_open():2049 · market_status():2075 · _eq_point():2090 · bot_new():2099 · rot_month():2140 · rot_due():2144 · bot_stats():2149 · us_session_open():2163 · _bars15():2168 · _real():2192
- L2196 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2203 · _pairs_rank():2241 · pairs_auto_list():2270 · bots_collect():2295 · _bot_used():2543 · bots_apply():2556 · _leg_trade():2700 · _pairs_apply():2714 · _rot_apply():2841 · _exit_reason():2920 · trail_spec():2940 · has_orders():2951 · apply_exits():2958 · _live_hit():3011 · orders_tick():3047 · _run_hooks():3120 · bots_tick():3131 · _bots_tick_acct():3146 · check_buzz():3228 · monitor_tick():3268 · worker_beat():3305 · worker_info():3314 · run_worker():3321 · _loop():3353 · start_monitor():3381 · monitor_status():3395

## engine.py — 11.852 Zeilen · ENGINE_VERSION 5.71
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1202 · _g_momentum():1206 · _g_form():1265 · _g_volume():1294 · _g_rr():1333 · _g_trend():1387 · _g_volat():1425 · grade():1464 · _grade_text():1506 · _fit():1550 · _state():1563 · _vol_x():1575 · _close_pos():1581 · setup_patterns():1587 · _touches():1741 · _touch_idx():1752 · _prior_trend():1763 · _st_done():1772 · _gp():1803 · _st_rect():1807 · _st_res():1862 · _seq():1918 · _st_tri():1934 · _env_line():1988 · _st_flag():1997 · _st_hs():2072 · st_patterns():2122 · st_geometry():2163
- L2176 v5.11 — mum formasyonları (bonus): candle_patterns():2186 · candles_for():2263 · candle_text():2268 · confirm_15m():2278 · swing_plan():2338 · ai_cfg():2424 · ai_regime():2435 · ai_prefilter():2457 · strat_universe():2486 · ai_evaluate():2504 · _day_chg():2563 · ai_fresh_breakout():2575 · ai_apply_15m():2586 · ai_summary():2600 · _row():2673 · _vals():2689 · _d():2703 · financials():2714 · extend_annual():2757 · cagr():2839 · yoy():2851 · sh_returns():2859 · fin_ratios():2901 · _share_chg():2931 · _money():2943 · _arrow():2954
- L2960 kalite skorları: piotroski():2961 · altman_z():3001 · consistency():3028
- L3061 değerleme: hist_eps_drop():3062 · value_path():3079 · value_sensitivity():3217 · dcf_start_fcf():3238 · dcf():3253 · reverse_dcf():3284 · pe_band():3307
- L3335 döngüsellik: _drawdowns():3336 · cyclicality():3361 · seasonality():3405 · _month_rets():3426 · seasonality_full():3438
- L3470 değer notu: _score_band():3476 · value_grade():3486
- L3579 grafik serileri: pe_series():3580 · pe_series_ttm():3601 · underwater():3652 · altman_contrib():3658 · _med():3724 · _pctl():3729 · _last_ok():3734 · _industry_type():3741 · class_metrics():3756 · _metric_scores():3784 · classify_company():3807
- L3876 iskonto oranı: capm():3877 · wacc_calc():3883 · _shares():3892 · _method():3899 · blend():3909 · _year_end_price():3969
- L3984 1) döngüsel & emtia: normalized_earnings():3985 · pb_roe():4020 · zigzag():4052 · _fy_end():4085 · cycle_timing():4097
- L4236 2) defansif: dividend_stats():4237 · ddm_two_stage():4298 · _trend():4311 · _row_check():4320 · defensive_models():4324 · _bn():4417
- L4427 3) büyüme teknolojisi: target_margin_dcf():4428 · reverse_target_dcf():4450 · ev_sales_regression():4471 · growth_models():4497 · recurring_checks():4556
- L4575 4) sermaye yoğun & donanım: roic_series():4576 · eva_value():4584 · hist_ev_ebitda():4604 · capital_models():4613 · cyclical_checks():4717
- L4745 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4747 · vol_ratio():4792 · price_gaps():4803 · tf_kind():4844 · _ib_row():4853 · _slope_word():4857 · _ma_row():4865 · _rsi_row():4883 · _macd_row():4900 · _stoch_row():4918 · _boll_row():4934 · _dir_row():4959 · _adx_row():4974 · _vol_row():4987 · _atr_row():5003 · _wt_row():5015 · _nw_row():5031 · _zones_row():5047 · _div_row():5074 · _vwap_row():5089 · indicator_board():5116
- L5216 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5221 · _spread():5226 · merge_quarters():5248 · quarter_path():5281
- L5417 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5423 · sec_fy_ends():5432 · fiscal_quarters():5456 · _med_d():5628 · hist_rev_drop():5633 · hist_cagr():5644 · driver_hist():5652 · driver_trough():5744 · driver_margin_defaults():5752 · driver_defaults():5764 · driver_path():5790 · driver_sensitivity():5985 · setup_geometry():6011 · order_blocks():6087 · volume_spikes():6176 · bot_cfg():6251 · bot_signal_ai():6272 · bot_signal_filter():6316 · bot_slot():6338 · pair_slot():6346 · bot_size():6353 · bot_manage():6374 · ichi_bot_params():6527 · ichi_market_params():6532 · ichi_market_name():6541 · strat_params():6553 · strat_info():6590
- L6774 Doppelter Donchian: donchian_series():6775 · donchian_sim():6801 · _vx_at():6824 · strat_donchian():6836
- L6890 Flagge nach starkem Anstieg: _flag_at():6891 · strat_flag():6929
- L6982 Ichimoku (v5.1): ichimoku_series():6983 · ichi_kumo_ages():7000 · ichi_fresh_trigger():7016 · ichi_grade():7031 · ichi_age_text():7043 · _ichi_ok():7055 · _ichi_trend_ok():7065 · _ichi_bounce():7077 · _ichi_weekly_masks():7090 · _ichi_rule_masks():7113 · _ichi_rule_note():7129 · _ichi_classic():7143 · _ichi_staged_flags():7209 · _ichi_staged():7222 · strat_ichimoku():7304 · ichi_status():7332 · kijun_stop():7367 · cloud_stop():7383
- L7407 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7408 · wavetrend_series():7428 · _wt_cross_up():7439 · _wt_touch():7444 · _wt_sig_at():7448 · strat_wavetrend():7463
- L7507 plan, teyitler, skor: strat_plan():7508 · _weekly():7614 · _ck():7632 · check_15m():7641 · checks_score():7652 · strat_checks():7663 · _strat_score():7937 · strat_evaluate():7941 · strat_apply_15m():7971 · strat_summary():7983 · strat_fresh():8009 · bot_signal_strat():8021 · channel_stop():8093
- L8107 grafikte çizim: _steps():8108 · strategy_geometry():8118
- L8354 backtest: describe_strategy():8360 · _bt_ichi_staged():8407 · backtest_strategy():8532 · cmf():8777 · momentum():8786 · vw_macd():8791 · div_inds():8853 · div_ind_text():8859 · div_series():8870 · div_context():8904 · _div_at():8923 · div_scan():8992 · div_signal_at():9006 · div_pack():9026 · div_targets():9048 · _div_hit_rows():9062 · strat_divergence():9075 · div_many():9162 · div_ind_stats():9191 · pair_key():9311 · pair_parse():9315 · pair_cfg():9329 · eg_pvalue():9347 · _ols():9360 · adf_t():9370 · half_life():9390 · eg_test():9405 · _pair_idx():9419 · pair_frame():9428 · pair_zscore():9440 · pair_backtest():9470 · pair_verdict():9570 · pair_analyze():9601 · pair_rank_key():9635 · pair_signal_live():9644 · rot_cfg():9706 · rot_universe():9722 · rot_frame():9735 · rot_scores():9754 · rot_pick():9790 · _month_last():9807 · _rot_risk_on():9815 · rot_backtest():9825 · rot_rank():9916 · _first_ok():9964 · _clamp():9972 · _bitem():9976 · core_inputs():9981 · _mult():10070 · core_models():10085 · _in_band():10165 · merge_methods():10169 · value_label():10191
- L10203 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10246 · yoy_weekly():10257 · _nearest():10280 · si_frame():10291 · si_kpis():10348 · _ts_naive():10384 · _split_factor():10389 · si_split_adjust():10398 · _anchor_curve():10441 · si_fill():10453
- L10539 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10571 · vol_regime():10579 · session_state():10624 · _et_index():10653 · c15_timing():10661 · bt26_plan():10701 · _bt_row():10731 · bt26_apply():10735
- L10894 v5.67 — Stock Brief: Faktor-Noten, sechs Eigenschaften, technisches Bild mit Zonen / Retest: grade_letter():10909 · _num_ok():10919 · _interp():10923 · _clip():10935 · _wmean():10939 · _pchg():10946 · _nz():10950 · brief_quarters():10954 · ttm_at():10971 · _naive():11009 · momentum_score():11018 · valuation_score():11052 · growth_score():11084 · profit_score():11102 · revisions_score():11122 · factor_grades():11153
- L11200 Eigenschaften (Traits): _tone_of():11201 · brief_traits():11205
- L11436 technisches Bild: _flip_zones():11437 · _brief_patterns():11480 · chart_read():11612
- L11810 Kurzfassung, Bull / Bear: brief_bull_bear():11811

## mock_data.py — 7.143 Zeilen · DATA_VERSION 5.71
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():127 · _num():136 · _g():144
- L153 Sembol evreni: _build_names():318 · company_name():342 · company_sector():346 · logo_url():350 · logo_state():365 · _logo_probe():373 · logo_check():392 · _logo_pool():408 · _seed():416
- L421 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():433 · _synth():445
- L468 Düşük seviye çekiciler: _clean_ohlc():470 · _split_batch():490 · _download():517 · _batch_short():531 · _batch_long():536 · _split_map():540 · _div_map():550 · get_history_max():563 · get_history():580 · get_ohlc():599 · _synth_intraday():611 · get_intraday():642 · get_live_tail():670 · add_emas():710
- L719 Fiyat özetleri (toplu): _ts_in():731 · us_hours():741 · _prev_session():759 · _et_min_de():769 · ext_window():776 · live_window():794 · live_merge():810 · us_regular_open():837 · ext_eligible():844 · market_phase():853 · _ext_phase_of():872 · _batch_ext():892 · _batch_ext5():899 · _ext_pick():905 · get_ext_quotes():977 · _ext_raw():1011 · get_ext():1029 · live_detail():1050 · binance_symbol():1069 · _utc_day():1076 · binance_daily():1084 · finnhub_quote():1111 · alt_quote():1136 · price_check():1142 · get_quotes():1155 · _batch_live():1198 · get_live_quotes():1202 · get_quote():1228 · _mock_index_item():1239 · get_index_summary():1248
- L1267 Şirket / sembol detayı: _fi_get():1269 · _ts():1285 · _type_desc():1298 · _real_detail():1305 · _mock_detail():1379 · get_company_detail():1412
- L1425 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1434 · _age():1439 · _thumb_url():1450 · _parse_news_item():1461 · get_company_news():1496 · get_watchlist_news():1512 · _search_news():1526 · _top_score():1561 · _top_pick():1569 · get_forex_news():1589
- L1636 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1658 · _calendar_all():1663 · _cal_tokens():1740 · cal_num():1747 · cal_eval():1760 · _tv_fmt():1774 · _tv_calendar():1789 · _attach_actuals():1824 · get_calendar_rows():1863
- L1912 Makro şerit, pariteler: _series_or_synth():1914 · get_macro_strip():1922 · fx_all():1944 · fx_pairs():1948 · fx_pair_for_symbol():1952 · fx_symbol():1957 · fx_meta():1961 · get_fx_list():1968 · get_fx_history():1980
- L1988 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1990 · get_sector_performance():1994 · get_sector_month_perf():2001 · get_sector_constituents():2016
- L2031 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2034 · get_earnings_map():2053 · earnings_days():2073
- L2085 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2087 · _fallback_movers():2100 · get_top_movers():2107 · get_top_losers():2119 · _mv_queries():2146 · _mv_screen():2169 · _mv_trending():2189 · mv_region():2205 · _mv_row():2215 · _mv_fill_ext():2244 · _mv_mock_pool():2295 · get_mover_pool():2313 · mv_default_session():2343 · mv_live():2350 · rank_movers():2369 · get_movers():2400
- L2412 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2419
- L2426 Yaklaşan IPO'lar: _mock_ipos():2428 · get_upcoming_ipos():2442
- L2519 Fear & Greed (CNN): _fg_label():2521 · get_fear_greed():2540
- L2562 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2565
- L2623 Sembol arama (yerel + Yahoo Search): _local_type():2629 · search_symbols():2644
- L2674 Teşhis: get_data_health():2677 · _num_money():2706 · _nasdaq_screener():2722 · _snapshot_fallback():2737 · get_market_snapshot():2757 · get_daily_batch():2789 · get_intraday_batch():2810 · _rss_fetch():2839 · _rss_to_items():2871 · _yahoo_rss():2900 · _google_rss():2909 · _dedupe_news():2917
- L2928 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2930 · get_statements():2946 · _fiscal_year0():2965 · _pct_val():2978 · get_analyst():2986 · get_dividends():3166 · _div_disk():3216 · _yh_chart_month():3247 · get_yield_px():3275 · get_risk_free():3304 · peer_group():3318 · is_cyclical_industry():3326 · peer_universe():3331 · peer_source():3357 · get_peers():3371 · usd_rate():3404 · _okv():3441 · _info_safe():3449 · info_shared():3471 · _info_of():3478 · _px_for():3484 · _snap_cap():3501 · _val_from_info():3513 · _val_fill():3558 · get_valuation():3643 · _val_alt():3682 · _val_empty():3734 · _val_disk():3739 · peer_refill():3762 · get_valuations():3791 · sec_ua():3841 · sec_status():3845 · _sec_down():3850 · _sec_get():3856 · sec_pack():3880 · sec_unpack():3887 · _sec_mirror():3895 · sec_mirror():3907 · _sec_cik_map():3916 · sec_cik():3931 · _sec_filings():3941 · _local():3958 · sec_parse_instance():3962 · sec_parse_labels():4002 · _humanize():4036 · _sec_label():4048 · _days():4059 · sec_revenue_breakdown():4066 · sec_kpis():4137 · _sec_folder():4201 · _sec_filing_data():4206 · get_revenue_breakdown():4233 · _rev_breakdown_direct():4252
- L4304 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4307
- L4407 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4410 · _sec_instant_series():4551 · _sec_periods():4602 · get_sec_quarterly():4616 · _sec_metric_series():4668 · _sec_facts_pack():4708 · get_av_quarterly():4773 · get_yf_quarterly_fin():4816 · _f_or_none():4870 · us_today():4875 · _nasdaq_earn_day():4879 · _finnhub_earn():4920 · earnings_week_start():4942 · get_earnings_week():4952 · _earn_scan():4971 · _yf_earn_dates():4983 · earnings_verdict():5005 · _earnings_info():5015 · get_earnings_info():5152 · uw_token():5192 · uw_status():5196 · _uw_get():5200 · get_uw_darkpool():5225 · text_sentiment():5319 · _mentions():5342 · is_focused():5373 · _reddit_token():5391 · _reddit_posts():5408 · get_reddit_trending():5446 · _stocktwits():5470 · x_token():5499 · _gate_ok():5508 · _gate_fail():5513 · _gate_ok_reset():5520 · _gate_msg():5524 · _x_posts():5532 · finnhub_key():5567 · _finnhub_social():5571 · _score_posts():5623 · sentiment_label():5645 · hype_level():5651 · _social_sentiment():5666 · get_sentiment():5768 · sentiment_reset():5786 · news_text_score():5862 · news_type():5876 · _nitem():5888 · alphavantage_key():5900 · brave_key():5904 · _rss_news():5908 · _gated():5924 · _news_google():5942 · company_news_more():5949 · _news_yahoo():5963 · _news_sa():5968 · _news_nasdaq():5973 · _news_finnhub():5977 · _news_av():5998 · _brave_get():6032 · _brave_ts():6037 · _news_brave():6053 · _x_web():6069 · _sec_8k():6093 · get_wsb_top():6139 · get_stocktwits_trending():6158 · _news_scan():6177 · _news_pulse():6221 · get_news_pulse():6265 · _rate_score():6284 · hype_index():6289 · overall_sentiment():6362 · get_market_pulse():6377 · market_pulse_reset():6396 · _sec_ttm():6414 · _sec_annual():6454 · get_latest_basis():6468
- L6537 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6582 · _finra_sym():6599 · finra_rows():6603 · _finra_si():6621 · get_share_profile():6651 · si_settlements():6700 · _mock_si():6715 · get_short_interest():6732 · si_schedule():6765
- L6778 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6783 · _mock_vix_bars():6802 · get_vix():6821
- L6836 v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI): get_insiders():6840 · implied_move():6896 · xai_key():6929 · _grok_prompt():6943 · _grok_text():6955 · _grok_fetch():6970 · _grok_job():7029 · grok_x():7042
- L7075 v5.69 — Schneller laden: alle Daten einer Aktie parallel vorladen, Watchlist im Hintergrund vorwärmen: _pf_jobs():7085 · _pf_run():7103 · prefetch_symbol():7110 · prefetch_bg():7119

## chart.py — 3.527 Zeilen · CHART_VERSION 5.71 · UI_VERSION 5.71
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1822 · world_clock():1836
- L1854 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1959 · session_radar():1973
- L1985 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2699 · semis_html():2704 · si_html():2709 · _ms_lt():2715 · _lt_ser():2723 · vix_data():2728 · vix_html():2775 · econ_html():3373 · _nokbd_sel():3446 · macro_available():3453 · macro_map():3457 · render_chart():3467 · check_alerts():3491 · alert_text():3525

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.71
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.71
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.71
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.71
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 5.71
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 934 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L125 Speicher, Daten, Zugang: _secret():126 · get_store():136 · _store_for():143 · _pending_local():150 · local_copy_box():161 · _yahoo():182 · CachedYahoo [class]:186 · get_source():196 · _intraday():204 · CachedIntraday [class]:209 · get_intraday():232 · gate():239
- L253 Formatierung: fmt():254 · cls():266 · badge():276
- L282 Formular: _opt():283 · _decimals():290 · group_inputs():295 · form():320 · _load_rec_cached():468 · load_rec():473 · ledger_df():479
- L487 Ergebnisse: metrics_table():488 · equity_chart():515 · dd_chart():527 · regime_tables():541 · trade_log():591 · hold_tab():612 · _chart_payload():666 · chart_tab():670 · model_note():698 · show_result():732 · run_now():827 · intro():844 · history_view():863 · run_picker():881 · main():908

## btlab/config.py — 746 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():52 · _n():57 · _i():62
- L66 strateji parametreleri (engine sınırlarıyla aynı)
- L267 filtreler
- L334 çıkışlar: strat_label():467 · spec_of():471 · field():475 · is_crypto():485 · visible():493 · _cast():512 · _num():528 · norm_group():536 · _compat():556 · default_cfg():588 · normalize():598 · clean_tickers():622 · flatten():631 · diff():644 · primary():655 · describe():675 · nice_key():683 · fmt_num():689 · nice_val():696 · cfg_hash():714 · _active():719 · summary():732

## btlab/universe.py — 221 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · offline_lists():121 · _cached():141 · resolve():150 · _done():216

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 590 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():27 · variants():38 · strat_params():47 · make():87 · _Base [class]:96 · Gen [class]:148 · _disk_path():411 · disk_get():420 · disk_put():436 · AIGen [class]:451 · ichimoku_tv():542 · tv_tag():557 · asof_true():561 · plan():569

## btlab/paper.py — 364 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():38 · vix_ctx():42 · params():51 · _ema():64 · PaperGen [class]:68

## btlab/exits.py — 446 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():314 · _cloud_stop_name():337 · _g():367 · _trail_name():374 · why_text():400

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 710 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():35 · _make_one():41 · _prewarm():50 · _gen():118 · warm_bars():137 · mday():146 · _sig_daily():151 · _noop():157 · run():161 · _intra_warn():427 · _realized_vol():444 · _sizing_run():450 · _side_kpis():458 · _mark_taken():470 · _vol_at():476 · _rank_inputs():483 · _rank_cv():489 · _when():501 · _trade():505 · trades_frame():629 · _checks():636 · _warnings():665 · _seal():677 · verdict():689

## btlab/metrics.py — 435 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():78 · _unit_path():128 · _num():156 · rank_day():164 · risk_returns():189 · _ret_path():253 · vol_returns():282 · side_returns():344 · returns():363 · kpis():368 · exposure():402 · deflated_sharpe():421

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 516 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():249 · _bar_ts():283 · build():290 · chart_height():498 · html():503 · frame_height():513

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

