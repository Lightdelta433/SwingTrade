# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 17.139 Zeilen · APP_VERSION 5.79
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():86 · _reload_lock():93 · _stale_opt():98
- L140 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():142 · _boot_config():155 · _acct_fx():197 · _monitor_boot():210
- L218 Tasarım sabitleri
- L267 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():272 · _light_fig():284 · _time_x():298 · _smooth_pan():316 · _no_overlap():336 · plot():372 · picked_x():387 · table():402 · button():406 · toggle():410 · lmap():437 · H():442 · _ai_cap_add():460
- L473 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():479 · _qp():534 · _pl_v514():558 · _profile_of_session():576 · _profile_load():607 · _save_state():647 · link():742 · _consume():748 · anchor():769 · reorder_merge():777 · apply_move():789 · move_item():810
- L872 Biçim yardımcıları: safe_url():874 · esc():879 · tr():884 · pct():894 · chg():904 · ext_html():915 · ext_text():921 · ext_row():926 · px_when():931 · pdec():945 · money():955 · big():963 · col():976 · _av_ini():983 · avatar():988 · svg_spark():1012 · src_chip():1027 · badge():1035 · seg():1039 · step_head():1064
- L1070 Stil
- L2225 Grafikler: _layout():2227 · _rangebreaks():2237 · _draws_v571():2270 · handle_chart_event():2286 · apply_pending_tf():2314 · render_big_chart():2323 · candle_label():2353 · price_chart():2361 · compute_tech():2394 · gauge():2420 · pivots():2435
- L2444 Üst bar + arama: render_search():2474 · theme_vars():2602 · theme_css():2616 · panel():2634 · notes_body():2640 · _notify_save():2672 · notify_settings():2687 · notify_pull():2777 · _pulse_live_impl():2814 · _tail_open():2836 · _chart_tail_body():2851 · account_body():2874 · render_sidebar():2925 · _ibkr_card():2975 · render_header():3017 · health_panel():3043
- L3060 BÖLÜM: PİYASALAR: range_controls():3062 · period_stats():3077
- L3092 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3098 · _est_snapshot():3105 · earnings_card():3113 · _ecal_item():3216 · _ecal_slot():3247 · render_earnings_week():3259 · _next_earn_txt():3326 · render_chart_panel():3340 · _beta_calc():3421 · _key_stats_html():3439 · grade_color():3531 · _grade_cached():3545 · _toggle_ind():3549 · render_tech():3554 · render_sr():3663 · news_link():3696 · news_rows():3705
- L3728 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3730 · list_event():3746 · _wl_set():3757 · watch_list_ui():3766 · _wl_resolve():3803 · _wl_pick():3826 · _wl_label():3842 · render_watchlist_compact():3847 · squarify():3897 · html_treemap():3940 · heat_color():3962 · render_sector_block():3967 · render_sector_map():3985 · _mv_cap_txt():4019 · _ipo_clean():4029 · _ipo_watch():4056 · render_movers():4073 · _toggle_wc():4158 · _world_clock_body():4163 · render_world_clock_block():4183 · _macro_fallback():4204 · _macro_section():4222 · _econ_section():4264 · _econ_mp():4287 · _econ_render():4294 · _econ_poll_impl():4311 · render_piyasalar():4335
- L4415 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4417 · value_bundle():4474 · _pe_hist():4596 · _eps_last_chain():4617 · vp_state():4667 · vp_kwargs():4748 · build_path():4778 · _vg_changed():4791 · _vg_reset():4807 · render_basis():4817 · value_cfg():4853 · _model_kwargs():4962 · fin_bar_chart():4966 · rgba():4984 · _clean():4992 · bar_fig():4996 · line_fig():5027 · eps_proj_fig():5047 · _scatter_pts():5077 · _label_slots():5090 · peer_scatter():5142 · fair_path_chart():5207 · quarter_bar_fig():5297 · _src_badge():5334 · render_quarters():5346 · _cell():5454 · _nm():5476 · _vmark():5481 · render_value():5492 · _vgrid_k():5560 · _vname_html():5566 · _brand_color():5578 · _full_name():5594 · render_value_head():5606 · _qv():5702
- L5714 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5725 · quarters_fig():5731 · _fy_tag():5785 · render_fund_quarters():5790 · _quarter_table():5849 · render_analyst_panel():5907 · _an_rating():5933 · _an_gauge():5941 · _an_chip():5965 · _an_cards():5972
- L6082 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():6113 · _fd_close():6117 · _fd_year_cb():6127 · _fd_cat_cb():6137 · _fd_chg():6143 · fd_fig():6155 · render_fund_drill():6202 · render_value_fundamentals():6352 · _sc_chg():6427 · _fund_rest():6433 · fmt_count():6499 · _fy_label():6512 · render_revenue_mix():6519
- L6615 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6620 · _ms():6633 · _rnd():6641 · render_lt_semis():6649 · _si_options():6678 · _si_label():6688 · _si_fmt_sh():6693 · si_data():6701 · render_lt_short():6729 · render_lt_vix():6792 · _quote_box():6806 · render_lt_quote():6814 · render_longterm():6824
- L6893 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6896 · get_regime():6909 · _flt_reset():6920 · cond_editor():6929 · render_filter_editor():6954
- L6985 kayıtlı filtreler: flt_snapshot():6986 · apply_pending_filter():6993 · render_saved_filters():7013 · _seed_journal():7074 · opp_chart():7087
- L7107 YAPAY ZEKA TRADE FIRSATLARI: _pl():7127 · _plf():7131 · st_overlay():7136 · _bar_date():7218 · render_flow_box():7225 · _sbar():7302 · render_market_pulse():7308 · render_sentiment_box():7381 · _pulse_section():7491 · strat_legend():7501 · render_st_focus():7523 · state_style():7601
- L7619 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7726 · bt26_session():7738 · bt26_counts():7748 · bt26_count_line():7757 · bt26_tag():7769 · bt26_detail_html():7779 · render_bt_lessons():7798
- L7856 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7857 · run_ai_scan():7864 · run_strat_scan():7942 · run_ichi_scan():7979 · ai_chart():8015 · push_notes():8042 · strat_steps_html():8085 · conf_checks_html():8096 · render_ai_opps():8121 · _live_pc():8318 · _side_chip():8326 · _side_cell():8337 · render_ai_detail():8342
- L8446 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8457 · toast_later():8462 · flush_toasts():8467 · orders_check():8472 · _demo_sig():8488 · _orders_live_impl():8497 · demo_state():8524 · demo_resolve():8534 · demo_order():8554 · demo_limit():8607 · _log_col():8619 · _demo_actions():8625 · alloc_html():8691 · bot_profit_fig():8708 · _bot_when():8732 · _bots_body():8739 · render_bots_section():8884 · render_demo():8896 · px_step():8906 · result_line():8920 · sltp_inputs():8931 · _next_tp():8991 · orders_editor():8997 · _acct_opt():9043 · _demo_acc_cb():9047 · render_demo_accounts():9054 · _demo_create_form():9082 · _demo_manage():9109 · rc_resolve():9182 · rc_options():9201 · _san():9210 · _is_frac():9214 · risk_size():9219 · render_risk_calc():9242 · breach_html():9359 · _guard_keys():9375 · _guard_cb():9380 · pl_b():9393 · render_risk_panel():9406 · render_pending():9495 · _render_demo_body():9571
- L9925 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9931 · div_settings_ui():9942 · div_guide_html():9997 · div_breakdown_html():10014 · _yf_period():10049
- L10055 Pair Lab: pl_cfg():10062 · pl_pairs():10069 · run_pair_lab():10082 · run_pair_detail():10109 · _pl_token():10121 · _pl_run_cb():10125 · _pl_to_bot_cb():10132 · _pl_kpi_row():10139 · render_pair_lab():10160 · render_pair_detail():10308
- L10386 Momentum rotation: ro_cfg():10391 · ro_universe():10400 · run_rotation():10407 · _ro_to_bot_cb():10424 · render_rotation():10429 · _worker_chip():10573 · _bot_uni_txt():10585 · _bot_size_txt():10592 · _bot_extra_html():10600 · _bot_auto_name():10658 · _bot_size_box():10669 · _flt_card():10677 · render_bot_form():10692 · _bot_form_special():10792 · _bot_add():10862 · render_short():10873 · render_own_filter():10911 · render_journal():11109
- L11169 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():11174 · _bt_quick_pick():11183 · _data_token():11189 · bt_cfg():11197 · _bt_xmin():11215 · _bt_reset():11221 · _bt_load():11231 · run_backtest():11264 · _bt_custom_rules():11285 · _bt_strategy_rules():11359 · _bt_strat_cb():11471 · _ichi_preset_cb():11478 · _bt_settings():11493 · _kpi():11552 · _bt_results():11557 · render_backtest():11801
- L11839 BÖLÜM: FOREX & HABERLER: _cal_sync():11844 · _cal_set():11848 · cal_currency_picker():11854 · render_calendar():11880 · render_forex():11955
- L12091 AKIŞ
- L12094 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():12110 · _eb_wave():12284 · _entry_bg():12290 · _pw_norm():12332 · _pw_hash():12336 · _pw_check_raw():12342 · _pw_check():12353 · _same():12367 · _norm_email():12371 · _rec():12375 · _users_of():12381 · auth_store():12393 · auth_load():12424 · auth_user():12433 · _auth_write():12439 · auth_upsert():12459 · auth_remove():12481 · auth_save():12490 · owner_key():12495 · _temp_password():12503 · secrets_snippet():12507 · _auth_guard():12519 · _auth_locked():12524 · _auth_fail():12535 · _client_tag():12539 · auth_valid():12549 · is_owner():12570 · _sign_in():12574 · _auth_header():12632 · _auth_msg():12639 · _set_mode():12645 · _btn_link():12652 · _mask_email():12656 · _send_code():12661 · _where_hint():12682 · render_auth():12693 · _render_reset():12828 · _mail_temp_pw():12958 · users_admin():12972 · setup_status():13024 · imprint_html():13079 · render_footer():13128
- L13166 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():13171 · _vault_when():13175 · _vault_sum_txt():13183 · _vault_check():13189 · browser_vault():13224 · render_vault_prompt():13265 · storage_line_html():13300 · _fx_loader():13498
- L13517 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13580 · _ai_strat_name():13588 · _ai_bot_kb():13598 · _ai_knowledge():13613 · _ai_looking():13627 · _ai_words():13656 · _ai_screen():13669 · _ai_chips():13716 · _ai_open():13743 · _ai_toggle():13749 · _ai_close():13753 · _ai_chip_cb():13757 · ai_explain():13764 · render_ai_launcher():13864 · _ai_md():13876 · _ai_msgs_html():13895 · ai_panel():13908
- L13964 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():14056 · _sb_icon_for():14061 · _sb_g():14066 · _sb_pick():14078 · _sb_wl():14092 · _sb_si_slim():14101 · sb_bundle():14110 · _sb_intraday():14197 · _sb_theme():14214 · _sb_news_lines():14220 · _sb_spark():14252 · _sb_hero():14267 · _sb_card():14345 · _sb_title():14349 · _sb_first_sentence():14355 · _sb_short():14361 · _sb_business_points():14379 · _sb_segments():14413 · _sb_overview():14427 · rb_cur():14706 · _sb_meter():14710 · _sb_adv():14716 · _sb_fund():14762 · _sb_chart():14875 · _sb_gauge():14988 · _sb_tech():15002 · _sb_news_fig():15138 · _sb_news():15192 · _sb_ago():15356 · _sb_ts():15372 · _sb_sent():15380 · _sb_xcard():15388 · _sb_split():15466 · _sb_grok_poll():15478 · render_brief():15486 · main():15745 · _mon():15804 · vtype_choice():15811 · checks_html():15830 · cycle_fig():15842 · _eq_prices():15873 · _demo_eq_series():15887 · yield_fig():15900 · debt_fig():15964 · timing_html():15982 · fair_value_html():16021 · _divst_live():16073 · _pays_dividend():16101 · _div_card():16127 · render_value_model():16142 · _fair_parts():16195 · _value_model_tail():16246 · render_model_drivers():16283 · render_value_future():16363 · _dcf_ok():16636 · _fcf_line():16641 · _dcf_card():16661 · _value_future_tail():16709 · parse_peers():16732 · render_peer_editor():16741 · _quote_card():16781 · _is_fin():16806 · render_value_peers():16815 · render_value_cycle():16965 · render_value_quality():17084

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.79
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

## engine.py — 11.987 Zeilen · ENGINE_VERSION 5.79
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

## mock_data.py — 7.194 Zeilen · DATA_VERSION 5.79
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

## chart.py — 3.705 Zeilen · CHART_VERSION 5.79 · UI_VERSION 5.79
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():117 · merge_cfg():122 · _to_4h():177 · _resample():198 · _to_weekly():207 · _to_monthly():211 · norm_lb():241 · lb_days():245 · _intraday_period():255 · lookback_start():265 · visible_bars():281 · chart_data():295 · lookback_note():322 · _ser():342 · build_payload():355 · key_zones():450 · data_token():471 · frontend_version():486 · _component():498 · missing_frontend():507 · _ver_tuple():855 · _list_version():863 · list_versions():868 · _list_component():880 · list_available():908 · sortable_list():912 · _macro_html():1072 · _macro_version():1079 · macro_versions():1084 · _macro_component():1097
- L1129 v5.12 — Browser-Sicherung (localStorage): _vault_component():1171 · vault():1185
- L1200 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1827 · world_clock():1841
- L1859 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1964 · session_radar():1978
- L1990 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2704 · semis_html():2709 · si_html():2714 · _ms_lt():2720 · _lt_ser():2728 · vix_data():2733 · vix_html():2780 · econ_html():3378 · _nokbd_sel():3451 · macro_available():3458 · macro_map():3462 · render_chart():3472
- L3494 v5.75 — Stock Brief: „Price, zones & momentum“ mit ziehbaren Bereichen (Kurs / RSI / MACD / ganze Höhe): _sbc_component():3635 · brief_chart():3654 · check_alerts():3669 · alert_text():3703

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.79
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.135 Zeilen · ECON_VERSION 5.79
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():92 · _rec():103 · _now():244 · _num():248 · _rnd():258 · _headers():262 · _get():267 · _post():278 · _note():295 · _get_retry():299 · set_keys():310 · _mdate():322 · _period_to_date():326 · _sdmx_rows():338 · _series():350 · _is_quarterly():356 · parse_oecd():368 · fetch_oecd():403 · parse_oecd_q():444 · parse_bls():483 · parse_dbnomics():508 · fetch_bls():528 · parse_bea():568 · fetch_bea():595 · parse_gh():617 · fetch_gh():639 · _wb_rows():665 · parse_wb_latest():673 · parse_wb_gold():688 · fetch_wb():711 · fetch_ecb():729 · _gidx():751 · _qidx():755 · transform():759 · encode():783 · _raw_of():795 · resolve():816 · _cinfo():844 · _g20():849 · xbars():853 · _qlab():893 · heat():897 · meta():922 · build_payload():927 · _snap_path():972 · load_snapshot():976 · save_snapshot():985 · _usable():997 · refresh():1001 · _set_snap():1043 · _bg_refresh():1049 · start_refresh():1062 · _due():1072 · get_econ():1085 · is_loading():1127 · reset_cache():1132

## worker.py — 150 Zeilen · WORKER_VERSION 5.79
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.79
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## connect.py — 1.079 Zeilen · CONNECT_VERSION 5.79
Eigenes Demo-Konto verknüpfen: Plattformen, nur lesen, verschlüsselte Schlüssel, Seitenleisten-Kachel, Dialog
- L1 Anfang: ConnectError [class]:56 · _num():61 · _call():69 · _hmac():97 · _snap():102 · _pos():108 · read_alpaca():122 · _orders():150 · _iso():186 · read_t212():193 · _okx():212 · _okx_home():228 · read_okx():239 · ro_okx():247 · _binance():255 · read_binance():261 · ro_binance():278 · _bybit():285 · read_bybit():298 · ro_bybit():311 · _bitget():316 · read_bitget():326 · split_id():382 · title():388 · fit():413 · _uid():438 · _masters():442 · _derive():450 · _keys():454 · _xor():460 · _seal():466 · _open():473 · _open_any():481 · can_save():491 · _plan():495 · _load():501 · _store():520 · forget():544 · creds():555 · _mark():567 · _refresh():571 · snap():585 · connect():599 · disconnect():631 · bot_can():641 · plan_save():653 · bot_accounts():670 · _bot_fetch():681 · bot_status():697 · wish_add():714 · wishes():730 · _ago():782 · _tag():787 · cards():793 · _row():819
- L850 strateji payları: _wait_snap():851 · _usd():861 · _bot_line():872 · _orders_html():898 · plan_ui():913 · plan_panel():982
- L997 bağlama penceresi: _form():998 · _other():1040 · body():1055 · launcher():1071

## alpaca_bot.py — 814 Zeilen · BOT_VERSION 1.4
Alpaca-Paper-Bot: Dip + Breakout (GitHub Action, ohne Server)
- L1 Anfang: BotError [class]:71 · dip_params():75 · brk_params():79 · Alpaca [class]:84 · session():204 · universe():218 · yahoo_prices():234 · load_prices():268 · check_prices():293 · dip_signals():305 · brk_signals():321 · _watch():348 · signals():357 · exit_due():363 · fnum():386 · cid():393 · parse():397 · flat():404 · ledger():410 · splits():445 · equity():470 · last_close():481 · cents():486 · px_s():492 · Desk [class]:496 · targets():541 · protect():553 · run():574 · buy_dip():647 · buy_brk():671 · buy_shares():689 · load_cfg():714 · summary():719 · public():734 · write_signals():742 · scan_only():755 · main():768

## kraken_bot.py — 340 Zeilen · BOT_VERSION 1.3
Kraken-Papierkonto: Ichimoku + Donchian (GitHub Action, nur öffentliche Daten)
- L1 Anfang: BotError [class]:68 · get():73 · candles():88 · funding():107 · Source [class]:116 · raw_trades():132 · account():151 · is_open():186 · report():190 · report_rank():213 · text():235 · load():266 · main():277

## kraken_rank.py — 219 Zeilen
Kraken-Papierkonto: Strong / Weak, allein und halb mit Ichimoku
- L1 Anfang: _json():29 · contracts():46 · binance():57 · choose():74 · advance():90 · weights():110 · Book [class]:120 · read():163 · write():170 · build():175

## journal.py — 634 Zeilen · JOURNAL_VERSION 1.1
Tagebücher je Strategie: Signale mit Kaufniveau, Stand, Ergebnis (GitHub Action)
- L1 Anfang: r2():36 · pct():41 · tag():45 · dstr():49 · load():53 · now_txt():60 · stamp():64 · dump():74 · follow():81 · placed():132 · stocks():155 · running_day():186 · yahoo():192 · band_levels():209 · crypto_levels():217 · tr():245 · crypto():254 · rank_rows():306 · dolt():331 · sql_sym():346 · chain():352 · black():361 · surface():369 · iv_at():382 · sell_plan():394 · buy_back():416 · sessions():431 · options():438 · _d():538 · _p():542 · _coins():546 · edits():569 · main():615

## okx_bot.py — 603 Zeilen · BOT_VERSION 1.2
OKX-Demo-Bot: Ichimoku und Donchian auf X-Perps (GitHub Action, nur Spielgeld)
- L1 Anfang: BotError [class]:77 · OkxError [class]:81 · sign():89 · Okx [class]:94 · num():140 · contracts():147 · prepare():163 · money():183 · settle():197 · positions():209 · stops():219 · fmt():236 · Desk [class]:244 · lab():328 · stop_now():361 · run():375 · enter():454 · probe():480 · keys():509 · wait_night():515 · today_data():524 · show():534 · main():543

## users_bot.py — 379 Zeilen · USERS_BOT_VERSION 5.79
Bot für die Demo-Konten der Nutzer: Pläne lesen, Alpaca und OKX, Statusdateien (GitHub Action, nur Spielgeld)
- L1 Anfang: configure():48 · read_state():57 · write_state():68 · done():79 · account_ids():88 · why():107 · run_alpaca():123 · order_counts():207 · run_watch():239 · run_okx():264 · main():315 · note():369

## ai_help.py — 471 Zeilen · AI_VERSION 5.79
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L320 sözlük: glossary():400
- L411 ana giriş: _norm_hist():412 · ask():427

## backtest_app.py — 1.155 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L1 Anfang: _btlab_hot_reload():30
- L135 Speicher, Daten, Zugang: _secret():136 · get_store():146 · _store_for():153 · _pending_local():160 · local_copy_box():171 · _price_box():192 · _boxed():201 · CachedYahoo [class]:232 · get_source():244 · _intraday():251 · CachedIntraday [class]:256 · _earn_dates():280 · _earn_src():286 · CachedEarnings [class]:290 · get_earnings():305 · get_intraday():314 · gate():321
- L335 Formatierung: fmt():336 · cls():348 · badge():358
- L364 Formular: _opt():365 · _decimals():372 · group_inputs():377 · _tmpl():410 · form():418 · _load_rec_cached():617 · load_rec():622 · ledger_df():628
- L636 Ergebnisse: metrics_table():637 · equity_chart():664 · dd_chart():676 · regime_tables():690 · trade_log():740 · hold_tab():761 · _check_data():815 · check_tab():827 · _chart_payload():850 · chart_tab():854 · model_note():882 · scan_card():932 · show_result():946 · run_now():1047 · intro():1064 · history_view():1083 · run_picker():1101 · main():1128

## btlab/config.py — 1.388 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():88 · _n():93 · _i():98 · _sec():102
- L109 strateji parametreleri (engine sınırlarıyla aynı): _uses():164
- L468 v2.0: Qullamaggie / Martin Luk (btlab/traders.py): _trd():506 · _base_fields():597 · _bo_form():766
- L783 v3.3: eigene Suche (btlab/own.py)
- L843 filtreler
- L911 çıkışlar: strat_label():1054 · spec_of():1058 · field():1062 · is_crypto():1072 · visible():1080 · _cast():1103 · _num():1119 · norm_group():1127 · strong_bo():1153 · _compat():1163 · fixed_now():1201 · default_cfg():1210 · normalize():1220 · clean_tickers():1245 · flatten():1254 · diff():1267 · primary():1278 · describe():1298 · nice_key():1306 · fmt_num():1312 · nice_val():1319 · cfg_hash():1346 · _active():1358 · summary():1371

## btlab/universe.py — 267 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():45 · _get():49 · _flat_cols():56 · parse_constituents():62 · parse_changes():69 · reconstruct():88 · is_member():103 · parse_iwm():113 · _iwm():127 · offline_lists():141 · _cached():161 · resolve():170 · _done():262

## btlab/data.py — 298 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69
- L108 v1.6: gün içi mumlar (kripto): clean_intraday():117 · IntradaySource [class]:137 · PickleIntraday [class]:255 · fingerprint():277 · calendar():286 · realized_vol():295

## btlab/strategies.py — 872 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: timeframe():31 · variants():45 · strat_params():67 · make():122 · _Base [class]:145 · Gen [class]:197 · CloudDay [class]:630 · _disk_path():693 · disk_get():702 · disk_put():718 · AIGen [class]:733 · ichimoku_tv():824 · tv_tag():839 · asof_true():843 · plan():851

## btlab/paper.py — 396 Zeilen
Backtest Lab v1.8: Studien-Strategien (VIX ETN, ORB-Retest, VP-MACD, KAMA) — PaperGen
- L1 Anfang: vix_symbols():40 · vix_ctx():44 · params():53 · _ema():67 · PaperGen [class]:71

## btlab/public.py — 267 Zeilen
Backtest Lab v1.9: öffentlich getestete Strategien (RSI(2), Double 7, IBS, …) — PubGen
- L1 Anfang: params():26
- L33 Börsenkalender (NYSE-Regelfeiertage): _holidays():34 · month_pos():48 · PubGen [class]:63 · why():232

## btlab/traders.py — 1.278 Zeilen
Backtest Lab v2.0: Qullamaggie / Martin Luk — Scan am Vorabend, Setup, Auslöser — TraderGen
- L1 Anfang: params():45
- L53 Scan: Rang im Universum + Marktfilter: market_code():54 · market_50():67 · growth():80 · _thr_market():85 · scan_ctx():113 · pack():147 · unpack():159
- L169 kleinere Kerzen: load_intraday():170 · _four():178
- L191 Tageswerte einer Aktie: _prev():192 · Daily [class]:196
- L241 Generator: TraderGen [class]:242 · chart_form():1213 · growth_at():1231 · stg_sec():1236 · why():1241

## btlab/fib.py — 285 Zeilen
Backtest Lab v3.5: Fibonacci-Rücksetzer (Limit oder Bestätigungskerze), Rangliste der Orders, Trade-Kontrolle
- L1 Anfang: params():29 · is_limit():37 · Fib [class]:41 · fib_ctx():191 · check_trade():230 · check_fig():251

## btlab/coins.py — 71 Zeilen
Backtest Lab v3.5: Universum Top 20 Coins je Tag — Kurspaket (Branch btlab-coins), CoinSource
- L1 Anfang: _read():19 · pack():30 · members():45 · CoinSource [class]:50

## btlab/usmarket.py — 249 Zeilen
Backtest Lab v2.2: ganzer US-Markt — Aktienliste (Nasdaq Trader), Kurspaket (Branch btlab-us), PackSource
- L1 Anfang: parse_traded():35 · scrub():58 · liquid():73 · write_pack():78 · Frames [class]:111 · Pack [class]:154 · pack():191 · PackSource [class]:235

## btlab/earnings.py — 158 Zeilen
Backtest Lab v2.1: Bilanztermine (SEC 8-K 2.02, Ersatz Yahoo) — EarningsSource, attach
- L1 Anfang: encode():23 · decode():32 · from_filings():36 · EarningsSource [class]:47 · FileEarnings [class]:109 · default_source():123 · active():128 · last_mask():132 · attach():143 · days_to():151

## btlab/exits.py — 530 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():29 · fill_px():33 · simulate():46 · _cloud_shown():365 · _cloud_stop_name():388 · _g():429 · _trail_name():436 · why_text():468

## btlab/filters.py — 220 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():18 · Market [class]:35 · allow():134 · vol_scale():194 · regime_size():203

## btlab/sim.py — 949 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen_key():40 · _make_one():46 · _prewarm():55 · _gen():123 · warm_bars():147 · warm_days():161 · mday():167 · _sig_daily():172 · _noop():178 · run():182 · _member_mask():550 · _trader_candles():561 · _trader_warn():598 · _scan_rec():608 · _earn_warn():618 · _intra_warn():628 · _realized_vol():650 · _sizing_run():656 · _side_kpis():676 · _mark_taken():688 · _vol_at():694 · _rank_inputs():701 · _rank_cv():707 · _when():719 · _trade():723 · trades_frame():868 · _checks():875 · _warnings():904 · _seal():916 · verdict():928

## btlab/metrics.py — 472 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():27 · norm_ppf():31 · _live():59 · _gross():66 · daily_book():79 · _unit_path():129 · _val_path():157 · _num():168 · rank_day():176 · risk_returns():203 · _ret_path():269 · vol_returns():298 · plan_returns():360 · side_returns():376 · returns():398 · kpis():403 · exposure():437 · deflated_sharpe():458

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 184 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():62 · lookahead_market():69 · _entry_bad():99 · execution():110 · data_quality():153 · sample_size():168 · market_builder():175

## btlab/chartdata.py — 699 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():32 · _r():39 · _s():43 · _Win [class]:48 · _labels():78 · _stock_state():85 · _decimals():96 · _cloud_panes():101 · _indicators():145 · _shapes():347 · _bar_ts():410 · build():417 · chart_height():681 · html():686 · frame_height():696

## btlab/store.py — 396 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · pending_runs():288 · copy_runs():295 · _f():329 · _num():341 · hold_txt():349 · _effect():358 · notes():368

## btlab/cli.py — 146 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

