# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 17.119 Zeilen · APP_VERSION 6.0
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():87 · _reload_lock():94 · _stale_opt():99
- L141 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():143 · _boot_config():156 · _monitor_boot():197
- L205 Tasarım sabitleri
- L252 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():257 · _light_fig():269 · _time_x():283 · _smooth_pan():301 · _no_overlap():321 · plot():357 · picked_x():372 · table():387 · button():391 · toggle():395 · lmap():422 · H():427 · _ai_cap_add():445
- L458 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():464 · _qp():519 · _pl_v514():543 · _profile_of_session():561 · _profile_load():592 · _save_state():632 · link():727 · _consume():733 · anchor():754 · reorder_merge():762 · apply_move():774 · move_item():795
- L857 Biçim yardımcıları: safe_url():859 · esc():864 · tr():869 · pct():879 · chg():889 · ext_html():900 · ext_text():906 · ext_row():911 · px_when():916 · pdec():930 · money():940 · big():948 · col():961 · _av_ini():968 · avatar():973 · svg_spark():997 · src_chip():1012 · badge():1020 · seg():1024 · step_head():1049
- L1055 Stil
- L2212 Grafikler: _layout():2214 · _rangebreaks():2225 · _draws_v571():2258 · handle_chart_event():2274 · apply_pending_tf():2302 · render_big_chart():2311 · candle_label():2341 · price_chart():2349 · compute_tech():2382 · gauge():2408 · pivots():2423
- L2432 Üst bar + arama: render_search():2462 · theme_vars():2587 · theme_css():2601 · panel():2619 · notes_body():2625 · _notify_save():2657 · notify_settings():2672 · notify_pull():2762 · _pulse_live_impl():2799 · _tail_open():2821 · _chart_tail_body():2836 · account_body():2859 · render_sidebar():2910 · _ibkr_card():2942 · _tape_body():2984 · page_hero():3000 · render_header():3025 · health_panel():3052
- L3069 BÖLÜM: PİYASALAR: range_controls():3071 · period_stats():3086
- L3101 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3107 · _est_snapshot():3114 · earnings_card():3122 · _ecal_item():3225 · _ecal_slot():3256 · render_earnings_week():3268 · _next_earn_txt():3335 · render_chart_panel():3349 · _beta_calc():3430 · _key_stats_html():3448 · grade_color():3540 · _grade_cached():3554 · _toggle_ind():3558 · render_tech():3563 · render_sr():3672 · news_link():3705 · news_rows():3714
- L3737 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3739 · list_event():3755 · _wl_set():3766 · watch_list_ui():3775 · _wl_resolve():3812 · _wl_pick():3835 · _wl_label():3851 · render_watchlist_compact():3856 · squarify():3906 · html_treemap():3949 · heat_color():3971 · render_sector_block():3976 · render_sector_map():3994 · _mv_cap_txt():4028 · _ipo_clean():4038 · _ipo_watch():4065 · render_movers():4082 · _toggle_wc():4167 · _world_clock_body():4172 · render_world_clock_block():4192 · _macro_fallback():4213 · _macro_section():4231 · _econ_section():4273 · _econ_mp():4296 · _econ_render():4303 · _econ_poll_impl():4320 · render_piyasalar():4344
- L4429 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4431 · value_bundle():4488 · _pe_hist():4610 · _eps_last_chain():4631 · vp_state():4681 · vp_kwargs():4762 · build_path():4792 · _vg_changed():4805 · _vg_reset():4821 · render_basis():4831 · value_cfg():4867 · _model_kwargs():4976 · fin_bar_chart():4980 · rgba():4998 · _clean():5006 · bar_fig():5010 · line_fig():5041 · eps_proj_fig():5061 · _scatter_pts():5091 · _label_slots():5104 · peer_scatter():5156 · fair_path_chart():5221 · quarter_bar_fig():5311 · _src_badge():5348 · render_quarters():5360 · _cell():5468 · _nm():5490 · _vmark():5495 · render_value():5506 · _vgrid_k():5573 · _vname_html():5579 · _brand_color():5591 · _full_name():5607 · render_value_head():5619 · _qv():5715
- L5727 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5738 · quarters_fig():5744 · _fy_tag():5798 · render_fund_quarters():5803 · _quarter_table():5862 · render_analyst_panel():5920 · _an_rating():5946 · _an_gauge():5954 · _an_chip():5978 · _an_cards():5985
- L6095 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():6126 · _fd_close():6130 · _fd_year_cb():6140 · _fd_cat_cb():6150 · _fd_chg():6156 · fd_fig():6168 · render_fund_drill():6215 · render_value_fundamentals():6365 · _sc_chg():6440 · _fund_rest():6446 · fmt_count():6512 · _fy_label():6525 · render_revenue_mix():6532
- L6628 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6633 · _ms():6646 · _rnd():6654 · render_lt_semis():6662 · _si_options():6691 · _si_label():6701 · _si_fmt_sh():6706 · si_data():6714 · render_lt_short():6742 · render_lt_vix():6805 · _quote_box():6819 · render_lt_quote():6827 · render_longterm():6837
- L6889 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6892 · get_regime():6905 · _flt_reset():6916 · cond_editor():6925 · render_filter_editor():6950
- L6981 kayıtlı filtreler: flt_snapshot():6982 · apply_pending_filter():6989 · render_saved_filters():7009 · _seed_journal():7070 · opp_chart():7083
- L7103 YAPAY ZEKA TRADE FIRSATLARI: _pl():7123 · _plf():7127 · st_overlay():7132 · _bar_date():7214 · render_flow_box():7221 · _sbar():7298 · render_market_pulse():7304 · render_sentiment_box():7377 · _pulse_section():7487 · strat_legend():7497 · render_st_focus():7519 · state_style():7597
- L7615 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7722 · bt26_session():7734 · bt26_counts():7744 · bt26_count_line():7753 · bt26_tag():7765 · bt26_detail_html():7775 · render_bt_lessons():7794
- L7852 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7853 · run_ai_scan():7860 · run_strat_scan():7938 · run_ichi_scan():7975 · ai_chart():8011 · push_notes():8038 · strat_steps_html():8081 · conf_checks_html():8092 · render_ai_opps():8117 · _live_pc():8314 · _side_chip():8322 · _side_cell():8333 · render_ai_detail():8338
- L8442 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8453 · toast_later():8458 · flush_toasts():8463 · orders_check():8468 · _demo_sig():8484 · _orders_live_impl():8493 · demo_state():8520 · demo_resolve():8530 · demo_order():8550 · demo_limit():8603 · _log_col():8615 · _demo_actions():8621 · alloc_html():8687 · bot_profit_fig():8704 · _bot_when():8728 · _bots_body():8735 · render_bots_section():8880 · render_demo():8892 · px_step():8902 · result_line():8916 · sltp_inputs():8927 · _next_tp():8987 · orders_editor():8993 · _acct_opt():9039 · _demo_acc_cb():9043 · render_demo_accounts():9050 · _demo_create_form():9078 · _demo_manage():9105 · rc_resolve():9178 · rc_options():9197 · _san():9206 · _is_frac():9210 · risk_size():9215 · render_risk_calc():9238 · breach_html():9355 · _guard_keys():9371 · _guard_cb():9376 · pl_b():9389 · render_risk_panel():9402 · render_pending():9491 · _render_demo_body():9567
- L9926 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9932 · div_settings_ui():9943 · div_guide_html():9998 · div_breakdown_html():10015 · _yf_period():10050
- L10056 Pair Lab: pl_cfg():10063 · pl_pairs():10070 · run_pair_lab():10083 · run_pair_detail():10110 · _pl_token():10122 · _pl_run_cb():10126 · _pl_to_bot_cb():10133 · _pl_kpi_row():10140 · render_pair_lab():10161 · render_pair_detail():10309
- L10387 Momentum rotation: ro_cfg():10392 · ro_universe():10401 · run_rotation():10408 · _ro_to_bot_cb():10425 · render_rotation():10430 · _worker_chip():10574 · _bot_uni_txt():10586 · _bot_size_txt():10593 · _bot_extra_html():10601 · _bot_auto_name():10659 · _bot_size_box():10670 · _flt_card():10678 · render_bot_form():10693 · _bot_form_special():10793 · _bot_add():10863 · render_short():10874 · render_own_filter():10903 · render_journal():11101
- L11161 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():11166 · _bt_quick_pick():11175 · _data_token():11181 · bt_cfg():11189 · _bt_xmin():11207 · _bt_reset():11213 · _bt_load():11223 · run_backtest():11256 · _bt_custom_rules():11277 · _bt_strategy_rules():11351 · _bt_strat_cb():11463 · _ichi_preset_cb():11470 · _bt_settings():11485 · _kpi():11544 · _bt_results():11549 · render_backtest():11793
- L11831 BÖLÜM: FOREX & HABERLER: _cal_sync():11836 · _cal_set():11840 · cal_currency_picker():11846 · render_calendar():11872 · render_forex():11947
- L12076 AKIŞ
- L12079 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():12095 · _eb_wave():12269 · _entry_bg():12275 · _pw_norm():12317 · _pw_hash():12321 · _pw_check_raw():12327 · _pw_check():12338 · _same():12352 · _norm_email():12356 · _rec():12360 · _users_of():12366 · auth_store():12378 · auth_load():12409 · auth_user():12418 · _auth_write():12424 · auth_upsert():12444 · auth_remove():12466 · auth_save():12473 · owner_key():12478 · _temp_password():12486 · secrets_snippet():12490 · _auth_guard():12502 · _auth_locked():12507 · _auth_fail():12518 · _client_tag():12522 · auth_valid():12532 · is_owner():12553 · _sign_in():12557 · _auth_header():12615 · _auth_msg():12622 · _set_mode():12628 · _btn_link():12635 · _mask_email():12639 · _send_code():12644 · _where_hint():12665 · render_auth():12676 · _render_reset():12811 · _mail_temp_pw():12941 · users_admin():12955 · setup_status():13007 · imprint_html():13062 · render_footer():13108
- L13146 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():13151 · _vault_when():13155 · _vault_sum_txt():13163 · _vault_check():13169 · browser_vault():13204 · render_vault_prompt():13245 · storage_line_html():13280 · _fx_loader():13478
- L13497 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13560 · _ai_strat_name():13568 · _ai_bot_kb():13578 · _ai_knowledge():13593 · _ai_looking():13607 · _ai_words():13636 · _ai_screen():13649 · _ai_chips():13696 · _ai_open():13723 · _ai_toggle():13729 · _ai_close():13733 · _ai_chip_cb():13737 · ai_explain():13744 · render_ai_launcher():13844 · _ai_md():13856 · _ai_msgs_html():13875 · ai_panel():13888
- L13944 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():14036 · _sb_icon_for():14041 · _sb_g():14046 · _sb_pick():14058 · _sb_wl():14072 · _sb_si_slim():14081 · sb_bundle():14090 · _sb_intraday():14177 · _sb_theme():14194 · _sb_news_lines():14200 · _sb_spark():14232 · _sb_hero():14247 · _sb_card():14325 · _sb_title():14329 · _sb_first_sentence():14335 · _sb_short():14341 · _sb_business_points():14359 · _sb_segments():14393 · _sb_overview():14407 · rb_cur():14686 · _sb_meter():14690 · _sb_adv():14696 · _sb_fund():14742 · _sb_chart():14855 · _sb_gauge():14968 · _sb_tech():14982 · _sb_news_fig():15118 · _sb_news():15172 · _sb_ago():15336 · _sb_ts():15352 · _sb_sent():15360 · _sb_xcard():15368 · _sb_split():15446 · _sb_grok_poll():15458 · render_brief():15466 · main():15725 · _mon():15784 · vtype_choice():15791 · checks_html():15810 · cycle_fig():15822 · _eq_prices():15853 · _demo_eq_series():15867 · yield_fig():15880 · debt_fig():15944 · timing_html():15962 · fair_value_html():16001 · _divst_live():16053 · _pays_dividend():16081 · _div_card():16107 · render_value_model():16122 · _fair_parts():16175 · _value_model_tail():16226 · render_model_drivers():16263 · render_value_future():16343 · _dcf_ok():16616 · _fcf_line():16621 · _dcf_card():16641 · _value_future_tail():16689 · parse_peers():16712 · render_peer_editor():16721 · _quote_card():16761 · _is_fin():16786 · render_value_peers():16795 · render_value_cycle():16945 · render_value_quality():17064

## backend.py — 3.401 Zeilen · BACKEND_VERSION 6.0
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

## engine.py — 11.987 Zeilen · ENGINE_VERSION 6.0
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
- L11436 technisches Bild: _flip_zones():11437 · _brief_patterns():11480 · chart_read():11640
- L11838 Kurzfassung, Bull / Bear: brief_focus():11839 · brief_horizon():11886 · brief_bull_bear():11946

## mock_data.py — 7.194 Zeilen · DATA_VERSION 6.0
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():127 · _safe_call():139 · _sflight():146 · _num():167 · _g():175
- L184 Sembol evreni: _build_names():349 · company_name():373 · company_sector():377 · logo_url():381 · logo_state():396 · _logo_probe():404 · logo_check():423 · _logo_pool():439 · _seed():447
- L452 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():464 · _synth():476
- L499 Düşük seviye çekiciler: _clean_ohlc():501 · _split_batch():521 · _download():548 · _batch_short():562 · _batch_long():567 · _split_map():571 · _div_map():581 · get_history_max():594 · get_history():611 · get_ohlc():630 · _synth_intraday():642 · get_intraday():673 · get_live_tail():701 · add_emas():741
- L750 Fiyat özetleri (toplu): _ts_in():762 · us_hours():772 · _prev_session():790 · _et_min_de():800 · ext_window():807 · live_window():825 · live_merge():841 · us_regular_open():868 · ext_eligible():875 · market_phase():884 · _ext_phase_of():903 · _batch_ext():923 · _batch_ext5():930 · _ext_pick():936 · get_ext_quotes():1008 · _ext_raw():1042 · get_ext():1060 · live_detail():1081 · binance_symbol():1100 · _utc_day():1107 · binance_daily():1115 · finnhub_quote():1142 · alt_quote():1167 · price_check():1173 · get_quotes():1186 · _batch_live():1229 · get_live_quotes():1233 · get_quote():1259 · _mock_index_item():1270 · get_index_summary():1279
- L1298 Şirket / sembol detayı: _fi_get():1300 · _ts():1316 · _type_desc():1329 · _real_detail():1336 · _mock_detail():1410 · get_company_detail():1443
- L1456 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1465 · _age():1470 · _thumb_url():1481 · _parse_news_item():1492 · get_company_news():1527 · get_watchlist_news():1543 · _search_news():1557 · _top_score():1592 · _top_pick():1600 · get_forex_news():1620
- L1667 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1689 · _calendar_all():1694 · _cal_tokens():1771 · cal_num():1778 · cal_eval():1791 · _tv_fmt():1805 · _tv_calendar():1820 · _attach_actuals():1855 · get_calendar_rows():1894
- L1943 Makro şerit, pariteler: _series_or_synth():1945 · get_macro_strip():1953 · fx_all():1975 · fx_pairs():1979 · fx_pair_for_symbol():1983 · fx_symbol():1988 · fx_meta():1992 · get_fx_list():1999 · get_fx_history():2011
- L2019 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():2021 · get_sector_performance():2025 · get_sector_month_perf():2032 · get_sector_constituents():2047
- L2062 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2065 · get_earnings_map():2084 · earnings_days():2104
- L2116 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2118 · _fallback_movers():2131 · get_top_movers():2138 · get_top_losers():2150 · _mv_queries():2177 · _mv_screen():2200 · _mv_trending():2220 · mv_region():2236 · _mv_row():2246 · _mv_fill_ext():2275 · _mv_mock_pool():2326 · get_mover_pool():2344 · mv_default_session():2374 · mv_live():2381 · rank_movers():2400 · get_movers():2431
- L2443 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2450
- L2457 Yaklaşan IPO'lar: _mock_ipos():2459 · get_upcoming_ipos():2473
- L2550 Fear & Greed (CNN): _fg_label():2552 · get_fear_greed():2571
- L2593 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2596
- L2654 Sembol arama (yerel + Yahoo Search): _local_type():2660 · search_symbols():2675
- L2705 Teşhis: get_data_health():2708 · _num_money():2737 · _nasdaq_screener():2753 · _snapshot_fallback():2768 · get_market_snapshot():2788 · get_daily_batch():2820 · get_intraday_batch():2841 · _rss_fetch():2870 · _rss_to_items():2902 · _yahoo_rss():2931 · _google_rss():2940 · _dedupe_news():2948
- L2959 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2961 · get_statements():2977 · _fiscal_year0():2996 · _pct_val():3009 · get_analyst():3017 · get_dividends():3197 · _div_disk():3247 · _yh_chart_month():3278 · get_yield_px():3306 · get_risk_free():3335 · peer_group():3349 · is_cyclical_industry():3357 · peer_universe():3362 · peer_source():3388 · get_peers():3402 · usd_rate():3435 · _okv():3472 · _info_safe():3480 · info_shared():3502 · _info_of():3509 · _px_for():3515 · _snap_cap():3532 · _val_from_info():3544 · _val_fill():3589 · get_valuation():3674 · _val_alt():3713 · _val_empty():3765 · _val_disk():3770 · peer_refill():3793 · get_valuations():3822 · sec_ua():3872 · sec_status():3876 · _sec_down():3881 · _sec_get():3887 · sec_pack():3911 · sec_unpack():3918 · _sec_mirror():3926 · sec_mirror():3938 · _sec_cik_map():3947 · sec_cik():3962 · _sec_filings():3972 · _local():3989 · sec_parse_instance():3993 · sec_parse_labels():4033 · _humanize():4067 · _sec_label():4079 · _days():4090 · sec_revenue_breakdown():4097 · sec_kpis():4168 · _sec_folder():4232 · _sec_filing_data():4237 · get_revenue_breakdown():4264 · _rev_breakdown_direct():4283
- L4335 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4338
- L4438 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4441 · _sec_instant_series():4582 · _sec_periods():4633 · get_sec_quarterly():4647 · _sec_metric_series():4699 · _sec_facts_pack():4739 · get_av_quarterly():4804 · get_yf_quarterly_fin():4847 · _f_or_none():4901 · us_today():4906 · _nasdaq_earn_day():4910 · _finnhub_earn():4951 · earnings_week_start():4973 · get_earnings_week():4983 · _earn_scan():5002 · _yf_earn_dates():5014 · earnings_verdict():5036 · _earnings_info():5046 · get_earnings_info():5183 · uw_token():5223 · uw_status():5227 · _uw_get():5231 · get_uw_darkpool():5256 · text_sentiment():5350 · _mentions():5373 · is_focused():5404 · _reddit_token():5422 · _reddit_posts():5439 · get_reddit_trending():5477 · _stocktwits():5501 · x_token():5530 · _gate_ok():5539 · _gate_fail():5544 · _gate_ok_reset():5551 · _gate_msg():5555 · _x_posts():5563 · finnhub_key():5598 · _finnhub_social():5602 · _score_posts():5654 · sentiment_label():5676 · hype_level():5682 · _social_sentiment():5697 · get_sentiment():5802 · _sentiment_fetch():5815 · sentiment_reset():5829 · news_text_score():5905 · news_type():5919 · _nitem():5931 · alphavantage_key():5943 · brave_key():5947 · _rss_news():5951 · _gated():5967 · _news_google():5985 · company_news_more():5992 · _news_yahoo():6006 · _news_sa():6011 · _news_nasdaq():6016 · _news_finnhub():6020 · _news_av():6041 · _brave_get():6075 · _brave_ts():6080 · _news_brave():6096 · _x_web():6112 · _sec_8k():6136 · get_wsb_top():6182 · get_stocktwits_trending():6201 · _news_scan():6220 · _news_pulse():6264 · get_news_pulse():6308 · _news_pulse_fetch():6321 · _rate_score():6336 · hype_index():6341 · overall_sentiment():6414 · get_market_pulse():6429 · market_pulse_reset():6447 · _sec_ttm():6465 · _sec_annual():6505 · get_latest_basis():6519
- L6588 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6633 · _finra_sym():6650 · finra_rows():6654 · _finra_si():6672 · get_share_profile():6702 · si_settlements():6751 · _mock_si():6766 · get_short_interest():6783 · si_schedule():6816
- L6829 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6834 · _mock_vix_bars():6853 · get_vix():6872
- L6887 v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI): get_insiders():6891 · implied_move():6947 · xai_key():6980 · _grok_prompt():6994 · _grok_text():7006 · _grok_fetch():7021 · _grok_job():7080 · grok_x():7093
- L7126 v5.69 — Schneller laden: alle Daten einer Aktie parallel vorladen, Watchlist im Hintergrund vorwärmen: _pf_jobs():7136 · _pf_run():7154 · prefetch_symbol():7161 · prefetch_bg():7170

## chart.py — 3.723 Zeilen · CHART_VERSION 6.0 · UI_VERSION 6.0
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():117 · merge_cfg():122 · _to_4h():177 · _resample():198 · _to_weekly():207 · _to_monthly():211 · norm_lb():241 · lb_days():245 · _intraday_period():255 · lookback_start():265 · visible_bars():281 · chart_data():295 · lookback_note():322 · _ser():342 · build_payload():355 · key_zones():450 · data_token():471 · frontend_version():486 · _component():498 · missing_frontend():507 · _ver_tuple():855 · _list_version():863 · list_versions():868 · _list_component():880 · list_available():908 · sortable_list():912 · _macro_html():1072 · _macro_version():1079 · macro_versions():1084 · _macro_component():1097
- L1129 v5.12 — Browser-Sicherung (localStorage): _vault_component():1171 · vault():1185
- L1200 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1827 · world_clock():1841
- L1859 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1964 · session_radar():1978
- L1990 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _ui_font():2712 · _lt_fill():2722 · semis_html():2727 · si_html():2732 · _ms_lt():2738 · _lt_ser():2746 · vix_data():2751 · vix_html():2798 · econ_html():3396 · _nokbd_sel():3469 · macro_available():3476 · macro_map():3480 · render_chart():3490
- L3512 v5.75 — Stock Brief: „Price, zones & momentum“ mit ziehbaren Bereichen (Kurs / RSI / MACD / ganze Höhe): _sbc_component():3653 · brief_chart():3672 · check_alerts():3687 · alert_text():3721

## pulse_ui.py — 621 Zeilen · UI_VERSION 6.0
Gestaltung (v6.0): Stylesheet, Schriften, Seitenkopf, Laufband, Index-Karten, Fear-&-Greed-Skala
- L1 Anfang: _e():38 · _nums():42 · _geo():60 · _thin():65 · _lab():74 · split_title():81 · hero():93 · tape_quotes():139 · _px():165 · tape_html():170 · spark():196 · index_card():210 · _fg_col():226 · sentiment_html():230 · _face():281

## macro.py — 1.053 Zeilen · MACRO_VERSION 6.0
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.135 Zeilen · ECON_VERSION 6.0
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():92 · _rec():103 · _now():244 · _num():248 · _rnd():258 · _headers():262 · _get():267 · _post():278 · _note():295 · _get_retry():299 · set_keys():310 · _mdate():322 · _period_to_date():326 · _sdmx_rows():338 · _series():350 · _is_quarterly():356 · parse_oecd():368 · fetch_oecd():403 · parse_oecd_q():444 · parse_bls():483 · parse_dbnomics():508 · fetch_bls():528 · parse_bea():568 · fetch_bea():595 · parse_gh():617 · fetch_gh():639 · _wb_rows():665 · parse_wb_latest():673 · parse_wb_gold():688 · fetch_wb():711 · fetch_ecb():729 · _gidx():751 · _qidx():755 · transform():759 · encode():783 · _raw_of():795 · resolve():816 · _cinfo():844 · _g20():849 · xbars():853 · _qlab():893 · heat():897 · meta():922 · build_payload():927 · _snap_path():972 · load_snapshot():976 · save_snapshot():985 · _usable():997 · refresh():1001 · _set_snap():1043 · _bg_refresh():1049 · start_refresh():1062 · _due():1072 · get_econ():1085 · is_loading():1127 · reset_cache():1132

## worker.py — 150 Zeilen · WORKER_VERSION 6.0
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 6.0
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 6.0
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 937 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():27
- L126 Speicher, Daten, Zugang: _secret():127 · get_store():137 · _store_for():144 · _pending_local():151 · local_copy_box():162 · _yahoo():183 · CachedYahoo [class]:187 · get_source():197 · _intraday():205 · CachedIntraday [class]:210 · get_intraday():233 · gate():240
- L254 Formatierung: fmt():255 · cls():267 · badge():277
- L283 Formular: _opt():284 · _decimals():291 · group_inputs():296 · form():321 · _load_rec_cached():471 · load_rec():476 · ledger_df():482
- L490 Ergebnisse: metrics_table():491 · equity_chart():518 · dd_chart():530 · regime_tables():544 · trade_log():594 · hold_tab():615 · _chart_payload():669 · chart_tab():673 · model_note():701 · show_result():735 · run_now():830 · intro():847 · history_view():866 · run_picker():884 · main():911

## btlab/config.py — 794 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():63 · _n():68 · _i():73
- L77 strateji parametreleri (engine sınırlarıyla aynı)
- L315 filtreler
- L382 çıkışlar: strat_label():515 · spec_of():519 · field():523 · is_crypto():533 · visible():541 · _cast():560 · _num():576 · norm_group():584 · _compat():604 · default_cfg():636 · normalize():646 · clean_tickers():670 · flatten():679 · diff():692 · primary():703 · describe():723 · nice_key():731 · fmt_num():737 · nice_val():744 · cfg_hash():762 · _active():767 · summary():780

## btlab/universe.py — 227 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():42 · _get():46 · _flat_cols():53 · parse_constituents():59 · parse_changes():66 · reconstruct():85 · is_member():100 · parse_iwm():110 · offline_lists():124 · _cached():144 · resolve():153 · _done():222

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 597 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():28 · variants():39 · strat_params():48 · make():91 · _Base [class]:103 · Gen [class]:155 · _disk_path():418 · disk_get():427 · disk_put():443 · AIGen [class]:458 · ichimoku_tv():549 · tv_tag():564 · asof_true():568 · plan():576

## btlab/paper.py — 364 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():38 · vix_ctx():42 · params():51 · _ema():64 · PaperGen [class]:68

## btlab/public.py — 267 Zeilen
Backtest Lab v1.9: öffentlich getestete Strategien (RSI(2), Double 7, IBS, …) — PubGen
- L1 Anfang: params():26
- L33 Börsenkalender (NYSE-Regelfeiertage): _holidays():34 · month_pos():48 · PubGen [class]:63 · why():232

## btlab/exits.py — 451 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · simulate():33 · _cloud_shown():316 · _cloud_stop_name():339 · _g():369 · _trail_name():376 · why_text():402

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 716 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():35 · _make_one():41 · _prewarm():50 · _gen():118 · warm_bars():137 · warm_days():146 · mday():152 · _sig_daily():157 · _noop():163 · run():167 · _intra_warn():433 · _realized_vol():450 · _sizing_run():456 · _side_kpis():464 · _mark_taken():476 · _vol_at():482 · _rank_inputs():489 · _rank_cv():495 · _when():507 · _trade():511 · trades_frame():635 · _checks():642 · _warnings():671 · _seal():683 · verdict():695

## btlab/metrics.py — 435 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():78 · _unit_path():128 · _num():156 · rank_day():164 · risk_returns():189 · _ret_path():253 · vol_returns():282 · side_returns():344 · returns():363 · kpis():368 · exposure():402 · deflated_sharpe():421

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 171 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · execution():99 · data_quality():140 · sample_size():155 · market_builder():162

## btlab/chartdata.py — 534 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():31 · _r():38 · _s():42 · _Win [class]:47 · _labels():77 · _stock_state():84 · _decimals():95 · _indicators():100 · _shapes():267 · _bar_ts():301 · build():308 · chart_height():516 · html():521 · frame_height():531

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

