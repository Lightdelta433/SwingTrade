# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 16.520 Zeilen · APP_VERSION 5.68
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Stock Brief → render_brief · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():192
- L200 Tasarım sabitleri
- L249 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():254 · _light_fig():266 · _time_x():280 · _smooth_pan():298 · _no_overlap():318 · plot():354 · picked_x():369 · table():384 · button():388 · toggle():392 · lmap():419 · H():424 · _ai_cap_add():442
- L455 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():461 · _qp():514 · _pl_v514():538 · _profile_of_session():556 · _profile_load():587 · _save_state():627 · link():722 · _consume():728 · anchor():749 · reorder_merge():757 · apply_move():769 · move_item():790
- L852 Biçim yardımcıları: safe_url():854 · esc():859 · tr():864 · pct():874 · chg():884 · ext_html():895 · ext_text():901 · ext_row():906 · px_when():911 · pdec():925 · money():935 · big():943 · col():956 · _av_ini():963 · avatar():968 · svg_spark():992 · src_chip():1007 · badge():1015 · seg():1019 · step_head():1044
- L1050 Stil
- L2186 Grafikler: _layout():2188 · _rangebreaks():2198 · handle_chart_event():2228 · apply_pending_tf():2256 · render_big_chart():2265 · candle_label():2294 · price_chart():2302 · compute_tech():2335 · gauge():2361 · pivots():2376
- L2385 Üst bar + arama: render_search():2415 · theme_vars():2543 · theme_css():2557 · panel():2575 · notes_body():2581 · _notify_save():2613 · notify_settings():2628 · notify_pull():2718 · _pulse_live_impl():2755 · _tail_open():2777 · _chart_tail_body():2792 · account_body():2815 · render_sidebar():2866 · _ibkr_card():2898 · render_header():2940 · health_panel():2966
- L2983 BÖLÜM: PİYASALAR: range_controls():2985 · period_stats():3000
- L3015 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3021 · _est_snapshot():3028 · earnings_card():3036 · _ecal_item():3139 · _ecal_slot():3170 · render_earnings_week():3182 · _next_earn_txt():3249 · render_chart_panel():3263 · grade_color():3353 · _grade_cached():3367 · _toggle_ind():3371 · render_tech():3376 · render_sr():3485 · news_link():3518 · news_rows():3527
- L3550 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3552 · list_event():3568 · _wl_set():3579 · watch_list_ui():3588 · _wl_resolve():3625 · _wl_pick():3648 · _wl_label():3664 · render_watchlist_compact():3669 · squarify():3719 · html_treemap():3762 · heat_color():3784 · render_sector_block():3789 · render_sector_map():3807 · _mv_cap_txt():3841 · _ipo_clean():3851 · _ipo_watch():3878 · render_movers():3895 · _toggle_wc():3980 · _world_clock_body():3985 · render_world_clock_block():4005 · _macro_fallback():4026 · _macro_section():4044 · _econ_section():4086 · _econ_mp():4109 · _econ_render():4116 · _econ_poll_impl():4133 · render_piyasalar():4157
- L4237 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4239 · value_bundle():4296 · _pe_hist():4414 · _eps_last_chain():4435 · vp_state():4485 · vp_kwargs():4566 · build_path():4596 · _vg_changed():4609 · _vg_reset():4625 · render_basis():4635 · value_cfg():4671 · _model_kwargs():4780 · fin_bar_chart():4784 · rgba():4802 · _clean():4810 · bar_fig():4814 · line_fig():4845 · eps_proj_fig():4865 · _scatter_pts():4895 · _label_slots():4908 · peer_scatter():4960 · fair_path_chart():5025 · quarter_bar_fig():5115 · _src_badge():5152 · render_quarters():5164 · _cell():5272 · _nm():5294 · _vmark():5299 · render_value():5310 · _vname_html():5374 · _brand_color():5386 · _full_name():5402 · render_value_head():5414 · _qv():5510
- L5522 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5533 · quarters_fig():5539 · _fy_tag():5593 · render_fund_quarters():5598 · _quarter_table():5657 · render_analyst_panel():5715 · _an_rating():5741 · _an_gauge():5749 · _an_chip():5773 · _an_cards():5780
- L5890 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5921 · _fd_close():5925 · _fd_year_cb():5935 · _fd_cat_cb():5945 · _fd_chg():5951 · fd_fig():5963 · render_fund_drill():6010 · render_value_fundamentals():6160 · _sc_chg():6235 · _fund_rest():6241 · fmt_count():6307 · _fy_label():6320 · render_revenue_mix():6327
- L6423 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6428 · _ms():6441 · _rnd():6449 · render_lt_semis():6457 · _si_options():6486 · _si_label():6496 · _si_fmt_sh():6501 · si_data():6509 · render_lt_short():6537 · render_lt_vix():6600 · _quote_box():6614 · render_lt_quote():6622 · render_longterm():6632
- L6701 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6704 · get_regime():6717 · _flt_reset():6728 · cond_editor():6737 · render_filter_editor():6762
- L6793 kayıtlı filtreler: flt_snapshot():6794 · apply_pending_filter():6801 · render_saved_filters():6821 · _seed_journal():6882 · opp_chart():6895
- L6915 YAPAY ZEKA TRADE FIRSATLARI: _pl():6935 · _plf():6939 · st_overlay():6944 · _bar_date():7026 · render_flow_box():7033 · _sbar():7110 · render_market_pulse():7116 · render_sentiment_box():7189 · _pulse_section():7299 · strat_legend():7309 · render_st_focus():7331 · state_style():7409
- L7427 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7534 · bt26_session():7546 · bt26_counts():7556 · bt26_count_line():7565 · bt26_tag():7577 · bt26_detail_html():7587 · render_bt_lessons():7606
- L7664 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7665 · run_ai_scan():7672 · run_strat_scan():7750 · run_ichi_scan():7787 · ai_chart():7823 · push_notes():7850 · strat_steps_html():7893 · conf_checks_html():7904 · render_ai_opps():7929 · _live_pc():8126 · _side_chip():8134 · _side_cell():8145 · render_ai_detail():8150
- L8254 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8265 · toast_later():8270 · flush_toasts():8275 · orders_check():8280 · _demo_sig():8296 · _orders_live_impl():8305 · demo_state():8332 · demo_resolve():8342 · demo_order():8362 · demo_limit():8415 · _log_col():8427 · _demo_actions():8433 · alloc_html():8499 · bot_profit_fig():8516 · _bot_when():8540 · _bots_body():8547 · render_bots_section():8692 · render_demo():8704 · px_step():8714 · result_line():8728 · sltp_inputs():8739 · _next_tp():8799 · orders_editor():8805 · _acct_opt():8851 · _demo_acc_cb():8855 · render_demo_accounts():8862 · _demo_create_form():8890 · _demo_manage():8917 · rc_resolve():8990 · rc_options():9009 · _san():9018 · _is_frac():9022 · risk_size():9027 · render_risk_calc():9050 · breach_html():9167 · _guard_keys():9183 · _guard_cb():9188 · pl_b():9201 · render_risk_panel():9214 · render_pending():9303 · _render_demo_body():9379
- L9733 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9739 · div_settings_ui():9750 · div_guide_html():9805 · div_breakdown_html():9822 · _yf_period():9857
- L9863 Pair Lab: pl_cfg():9870 · pl_pairs():9877 · run_pair_lab():9890 · run_pair_detail():9917 · _pl_token():9929 · _pl_run_cb():9933 · _pl_to_bot_cb():9940 · _pl_kpi_row():9947 · render_pair_lab():9968 · render_pair_detail():10116
- L10194 Momentum rotation: ro_cfg():10199 · ro_universe():10208 · run_rotation():10215 · _ro_to_bot_cb():10232 · render_rotation():10237 · _worker_chip():10381 · _bot_uni_txt():10393 · _bot_size_txt():10400 · _bot_extra_html():10408 · _bot_auto_name():10466 · _bot_size_box():10477 · _flt_card():10485 · render_bot_form():10500 · _bot_form_special():10600 · _bot_add():10670 · render_short():10681 · render_own_filter():10711 · render_journal():10909
- L10969 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10974 · _bt_quick_pick():10983 · _data_token():10989 · bt_cfg():10997 · _bt_xmin():11015 · _bt_reset():11021 · _bt_load():11031 · run_backtest():11064 · _bt_custom_rules():11085 · _bt_strategy_rules():11159 · _bt_strat_cb():11271 · _ichi_preset_cb():11278 · _bt_settings():11293 · _kpi():11352 · _bt_results():11357 · render_backtest():11601
- L11639 BÖLÜM: FOREX & HABERLER: _cal_sync():11644 · _cal_set():11648 · cal_currency_picker():11654 · render_calendar():11680 · render_forex():11755
- L11889 AKIŞ
- L11892 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11908 · _eb_wave():12042 · _entry_bg():12048 · _pw_norm():12085 · _pw_hash():12089 · _pw_check_raw():12095 · _pw_check():12106 · _same():12120 · _norm_email():12124 · _rec():12128 · _users_of():12134 · auth_store():12146 · auth_load():12177 · auth_user():12186 · _auth_write():12192 · auth_upsert():12212 · auth_remove():12234 · auth_save():12241 · owner_key():12246 · _temp_password():12254 · secrets_snippet():12258 · _auth_guard():12270 · _auth_locked():12275 · _auth_fail():12286 · _client_tag():12290 · auth_valid():12300 · is_owner():12321 · _sign_in():12325 · _auth_header():12383 · _auth_msg():12390 · _set_mode():12396 · _btn_link():12403 · _mask_email():12407 · _send_code():12412 · _where_hint():12433 · render_auth():12444 · _render_reset():12579 · _mail_temp_pw():12709 · users_admin():12723 · setup_status():12775 · imprint_html():12830 · render_footer():12876
- L12914 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12919 · _vault_when():12923 · _vault_sum_txt():12931 · _vault_check():12937 · browser_vault():12972 · render_vault_prompt():13013 · storage_line_html():13048 · _fx_loader():13218
- L13237 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13300 · _ai_strat_name():13308 · _ai_bot_kb():13318 · _ai_knowledge():13333 · _ai_looking():13347 · _ai_words():13376 · _ai_screen():13389 · _ai_chips():13436 · _ai_open():13463 · _ai_toggle():13469 · _ai_close():13473 · _ai_chip_cb():13477 · ai_explain():13484 · render_ai_launcher():13578 · _ai_md():13590 · _ai_msgs_html():13609 · ai_panel():13622
- L13678 v5.67 — Stock Brief („Search a stock“): Suche, Kopfkarte, Tabs Overview · Fundamentals · Technicals · News & X: _sbi():13770 · _sb_icon_for():13775 · _sb_g():13780 · _sb_pick():13792 · _sb_wl():13806 · sb_bundle():13816 · _sb_intraday():13897 · _sb_theme():13914 · _sb_news_lines():13920 · _sb_spark():13952 · _sb_hero():13967 · _sb_card():14045 · _sb_title():14049 · _sb_first_sentence():14055 · _sb_segments():14061 · _sb_overview():14075 · rb_cur():14270 · _sb_meter():14274 · _sb_adv():14280 · _sb_fund():14326 · _sb_chart():14439 · _sb_gauge():14570 · _sb_tech():14584 · _sb_news_fig():14690 · _sb_news():14744 · _sb_xcard():14847 · _sb_split():14925 · _sb_grok_poll():14937 · render_brief():14945 · main():15131 · _mon():15185 · vtype_choice():15192 · checks_html():15211 · cycle_fig():15223 · _eq_prices():15254 · _demo_eq_series():15268 · yield_fig():15281 · debt_fig():15345 · timing_html():15363 · fair_value_html():15402 · _divst_live():15454 · _pays_dividend():15482 · _div_card():15508 · render_value_model():15523 · _fair_parts():15576 · _value_model_tail():15627 · render_model_drivers():15664 · render_value_future():15744 · _dcf_ok():16017 · _fcf_line():16022 · _dcf_card():16042 · _value_future_tail():16090 · parse_peers():16113 · render_peer_editor():16122 · _quote_card():16162 · _is_fin():16187 · render_value_peers():16196 · render_value_cycle():16346 · render_value_quality():16465

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.68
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

## engine.py — 11.711 Zeilen · ENGINE_VERSION 5.68
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · extend_annual():2749 · cagr():2831 · yoy():2843 · sh_returns():2851 · fin_ratios():2893 · _share_chg():2923 · _money():2935 · _arrow():2946
- L2952 kalite skorları: piotroski():2953 · altman_z():2993 · consistency():3020
- L3053 değerleme: hist_eps_drop():3054 · value_path():3071 · value_sensitivity():3209 · dcf_start_fcf():3230 · dcf():3245 · reverse_dcf():3276 · pe_band():3299
- L3327 döngüsellik: _drawdowns():3328 · cyclicality():3353 · seasonality():3397 · _month_rets():3418 · seasonality_full():3430
- L3462 değer notu: _score_band():3468 · value_grade():3478
- L3571 grafik serileri: pe_series():3572 · pe_series_ttm():3593 · underwater():3644 · altman_contrib():3650 · _med():3716 · _pctl():3721 · _last_ok():3726 · _industry_type():3733 · class_metrics():3748 · _metric_scores():3776 · classify_company():3799
- L3868 iskonto oranı: capm():3869 · wacc_calc():3875 · _shares():3884 · _method():3891 · blend():3901 · _year_end_price():3961
- L3976 1) döngüsel & emtia: normalized_earnings():3977 · pb_roe():4012 · zigzag():4044 · _fy_end():4077 · cycle_timing():4089
- L4228 2) defansif: dividend_stats():4229 · ddm_two_stage():4290 · _trend():4303 · _row_check():4312 · defensive_models():4316 · _bn():4409
- L4419 3) büyüme teknolojisi: target_margin_dcf():4420 · reverse_target_dcf():4442 · ev_sales_regression():4463 · growth_models():4489 · recurring_checks():4548
- L4567 4) sermaye yoğun & donanım: roic_series():4568 · eva_value():4576 · hist_ev_ebitda():4596 · capital_models():4605 · cyclical_checks():4709
- L4737 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4739 · vol_ratio():4784 · price_gaps():4795 · tf_kind():4836 · _ib_row():4845 · _slope_word():4849 · _ma_row():4857 · _rsi_row():4875 · _macd_row():4892 · _stoch_row():4910 · _boll_row():4926 · _dir_row():4951 · _adx_row():4966 · _vol_row():4979 · _atr_row():4995 · _wt_row():5007 · _nw_row():5023 · _zones_row():5039 · _div_row():5066 · _vwap_row():5081 · indicator_board():5108
- L5208 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5213 · _spread():5218 · merge_quarters():5240 · quarter_path():5273
- L5409 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5415 · sec_fy_ends():5424 · fiscal_quarters():5448 · _med_d():5620 · hist_rev_drop():5625 · hist_cagr():5636 · driver_hist():5644 · driver_trough():5736 · driver_margin_defaults():5744 · driver_defaults():5756 · driver_path():5782 · driver_sensitivity():5977 · setup_geometry():6003 · order_blocks():6079 · volume_spikes():6168 · bot_cfg():6243 · bot_signal_ai():6264 · bot_signal_filter():6308 · bot_slot():6330 · pair_slot():6338 · bot_size():6345 · bot_manage():6366 · ichi_bot_params():6519 · ichi_market_params():6524 · ichi_market_name():6533 · strat_params():6545 · strat_info():6582
- L6766 Doppelter Donchian: donchian_series():6767 · donchian_sim():6793 · _vx_at():6816 · strat_donchian():6828
- L6882 Flagge nach starkem Anstieg: _flag_at():6883 · strat_flag():6921
- L6974 Ichimoku (v5.1): ichimoku_series():6975 · ichi_kumo_ages():6992 · ichi_fresh_trigger():7008 · ichi_grade():7023 · ichi_age_text():7035 · _ichi_ok():7047 · _ichi_trend_ok():7057 · _ichi_bounce():7069 · _ichi_weekly_masks():7082 · _ichi_rule_masks():7105 · _ichi_rule_note():7121 · _ichi_classic():7135 · _ichi_staged_flags():7201 · _ichi_staged():7214 · strat_ichimoku():7296 · ichi_status():7324 · kijun_stop():7359 · cloud_stop():7375
- L7399 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7400 · wavetrend_series():7420 · _wt_cross_up():7431 · _wt_touch():7436 · _wt_sig_at():7440 · strat_wavetrend():7455
- L7499 plan, teyitler, skor: strat_plan():7500 · _weekly():7606 · _ck():7624 · check_15m():7633 · checks_score():7644 · strat_checks():7655 · _strat_score():7929 · strat_evaluate():7933 · strat_apply_15m():7963 · strat_summary():7975 · strat_fresh():8001 · bot_signal_strat():8013 · channel_stop():8085
- L8099 grafikte çizim: _steps():8100 · strategy_geometry():8110
- L8346 backtest: describe_strategy():8352 · _bt_ichi_staged():8399 · backtest_strategy():8524 · cmf():8769 · momentum():8778 · vw_macd():8783 · div_inds():8845 · div_ind_text():8851 · div_series():8862 · div_context():8896 · _div_at():8915 · div_scan():8984 · div_signal_at():8998 · div_pack():9018 · div_targets():9040 · _div_hit_rows():9054 · strat_divergence():9067 · div_many():9154 · div_ind_stats():9183 · pair_key():9303 · pair_parse():9307 · pair_cfg():9321 · eg_pvalue():9339 · _ols():9352 · adf_t():9362 · half_life():9382 · eg_test():9397 · _pair_idx():9411 · pair_frame():9420 · pair_zscore():9432 · pair_backtest():9462 · pair_verdict():9562 · pair_analyze():9593 · pair_rank_key():9627 · pair_signal_live():9636 · rot_cfg():9698 · rot_universe():9714 · rot_frame():9727 · rot_scores():9746 · rot_pick():9782 · _month_last():9799 · _rot_risk_on():9807 · rot_backtest():9817 · rot_rank():9908 · _first_ok():9956 · _clamp():9964 · _bitem():9968 · core_inputs():9973 · _mult():10062 · core_models():10077 · _in_band():10157 · merge_methods():10161 · value_label():10183
- L10195 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10238 · yoy_weekly():10249 · _nearest():10272 · si_frame():10283 · si_kpis():10340 · _ts_naive():10376 · _split_factor():10381 · si_split_adjust():10390 · _anchor_curve():10433 · si_fill():10445
- L10531 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10563 · vol_regime():10571 · session_state():10616 · _et_index():10645 · c15_timing():10653 · bt26_plan():10693 · _bt_row():10723 · bt26_apply():10727
- L10886 v5.67 — Stock Brief: Faktor-Noten, sechs Eigenschaften, technisches Bild mit Zonen / Retest: grade_letter():10901 · _num_ok():10911 · _interp():10915 · _clip():10927 · _wmean():10931 · _pchg():10938 · _nz():10942 · brief_quarters():10946 · ttm_at():10963 · _naive():11001 · momentum_score():11010 · valuation_score():11044 · growth_score():11076 · profit_score():11094 · revisions_score():11114 · factor_grades():11145
- L11192 Eigenschaften (Traits): _tone_of():11193 · brief_traits():11197
- L11428 technisches Bild: _flip_zones():11429 · chart_read():11472
- L11669 Kurzfassung, Bull / Bear: brief_bull_bear():11670

## mock_data.py — 6.955 Zeilen · DATA_VERSION 5.68
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · get_live_tail():646 · add_emas():686
- L695 Fiyat özetleri (toplu): _ts_in():707 · us_hours():717 · _prev_session():735 · _et_min_de():745 · ext_window():752 · live_window():770 · live_merge():786 · us_regular_open():813 · ext_eligible():820 · market_phase():829 · _ext_phase_of():848 · _batch_ext():868 · _batch_ext5():875 · _ext_pick():881 · get_ext_quotes():953 · _ext_raw():987 · get_ext():1005 · live_detail():1026 · binance_symbol():1045 · _utc_day():1052 · binance_daily():1060 · finnhub_quote():1087 · alt_quote():1112 · price_check():1118 · get_quotes():1131 · _batch_live():1174 · get_live_quotes():1178 · get_quote():1204 · _mock_index_item():1215 · get_index_summary():1224
- L1243 Şirket / sembol detayı: _fi_get():1245 · _ts():1261 · _type_desc():1274 · _real_detail():1281 · _mock_detail():1355 · get_company_detail():1388
- L1401 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1410 · _age():1415 · _thumb_url():1426 · _parse_news_item():1437 · get_company_news():1472 · get_watchlist_news():1488 · _search_news():1502 · _top_score():1537 · _top_pick():1545 · get_forex_news():1565
- L1612 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1634 · _calendar_all():1639 · _cal_tokens():1716 · cal_num():1723 · cal_eval():1736 · _tv_fmt():1750 · _tv_calendar():1765 · _attach_actuals():1800 · get_calendar_rows():1839
- L1888 Makro şerit, pariteler: _series_or_synth():1890 · get_macro_strip():1898 · fx_all():1920 · fx_pairs():1924 · fx_pair_for_symbol():1928 · fx_symbol():1933 · fx_meta():1937 · get_fx_list():1944 · get_fx_history():1956
- L1964 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1966 · get_sector_performance():1970 · get_sector_month_perf():1977 · get_sector_constituents():1992
- L2007 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():2010 · get_earnings_map():2029 · earnings_days():2049
- L2061 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():2063 · _fallback_movers():2076 · get_top_movers():2083 · get_top_losers():2095 · _mv_queries():2122 · _mv_screen():2145 · _mv_trending():2165 · mv_region():2181 · _mv_row():2191 · _mv_fill_ext():2220 · _mv_mock_pool():2271 · get_mover_pool():2289 · mv_default_session():2319 · mv_live():2326 · rank_movers():2345 · get_movers():2376
- L2388 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2395
- L2402 Yaklaşan IPO'lar: _mock_ipos():2404 · get_upcoming_ipos():2418
- L2495 Fear & Greed (CNN): _fg_label():2497 · get_fear_greed():2516
- L2538 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2541
- L2599 Sembol arama (yerel + Yahoo Search): _local_type():2605 · search_symbols():2620
- L2650 Teşhis: get_data_health():2653 · _num_money():2682 · _nasdaq_screener():2698 · _snapshot_fallback():2713 · get_market_snapshot():2733 · get_daily_batch():2765 · get_intraday_batch():2786 · _rss_fetch():2815 · _rss_to_items():2847 · _yahoo_rss():2876 · _google_rss():2885 · _dedupe_news():2893
- L2904 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2906 · get_statements():2922 · _fiscal_year0():2941 · _pct_val():2954 · get_analyst():2962 · get_dividends():3142 · _div_disk():3192 · _yh_chart_month():3223 · get_yield_px():3251 · get_risk_free():3280 · peer_group():3294 · is_cyclical_industry():3302 · peer_universe():3307 · peer_source():3333 · get_peers():3347 · usd_rate():3380 · _okv():3417 · _info_safe():3425 · _px_for():3446 · _snap_cap():3463 · _val_from_info():3475 · _val_fill():3520 · get_valuation():3605 · _val_alt():3644 · _val_empty():3696 · _val_disk():3701 · peer_refill():3724 · get_valuations():3753 · sec_ua():3803 · sec_status():3807 · _sec_down():3812 · _sec_get():3818 · sec_pack():3842 · sec_unpack():3849 · _sec_mirror():3857 · sec_mirror():3869 · _sec_cik_map():3878 · sec_cik():3893 · _sec_filings():3903 · _local():3920 · sec_parse_instance():3924 · sec_parse_labels():3964 · _humanize():3998 · _sec_label():4010 · _days():4021 · sec_revenue_breakdown():4028 · sec_kpis():4099 · _sec_folder():4163 · _sec_filing_data():4168 · get_revenue_breakdown():4195 · _rev_breakdown_direct():4214
- L4266 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4269
- L4369 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4372 · _sec_instant_series():4513 · _sec_periods():4564 · get_sec_quarterly():4578 · _sec_metric_series():4630 · _sec_facts_pack():4670 · get_av_quarterly():4735 · get_yf_quarterly_fin():4778 · _f_or_none():4832 · us_today():4837 · _nasdaq_earn_day():4841 · _finnhub_earn():4882 · earnings_week_start():4904 · get_earnings_week():4914 · _earn_scan():4933 · _yf_earn_dates():4945 · earnings_verdict():4967 · _earnings_info():4977 · get_earnings_info():5114 · uw_token():5154 · uw_status():5158 · _uw_get():5162 · get_uw_darkpool():5187 · text_sentiment():5281 · _mentions():5304 · _reddit_token():5321 · _reddit_posts():5338 · get_reddit_trending():5376 · _stocktwits():5400 · x_token():5429 · _gate_ok():5438 · _gate_fail():5443 · _gate_ok_reset():5450 · _gate_msg():5454 · _x_posts():5462 · finnhub_key():5497 · _finnhub_social():5501 · _score_posts():5553 · sentiment_label():5575 · hype_level():5581 · _social_sentiment():5596 · get_sentiment():5696 · sentiment_reset():5714 · news_text_score():5790 · news_type():5804 · _nitem():5816 · alphavantage_key():5828 · brave_key():5832 · _rss_news():5836 · _gated():5852 · _news_google():5870 · _news_yahoo():5876 · _news_sa():5881 · _news_nasdaq():5886 · _news_finnhub():5890 · _news_av():5911 · _brave_get():5945 · _brave_ts():5950 · _news_brave():5966 · _x_web():5982 · _sec_8k():6006 · get_wsb_top():6052 · get_stocktwits_trending():6071 · _news_scan():6090 · _news_pulse():6133 · get_news_pulse():6177 · _rate_score():6196 · hype_index():6201 · overall_sentiment():6274 · get_market_pulse():6289 · market_pulse_reset():6308 · _sec_ttm():6326 · _sec_annual():6366 · get_latest_basis():6380
- L6449 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6494 · _finra_sym():6511 · finra_rows():6515 · _finra_si():6533 · get_share_profile():6563 · si_settlements():6612 · _mock_si():6627 · get_short_interest():6644 · si_schedule():6677
- L6690 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6695 · _mock_vix_bars():6714 · get_vix():6733
- L6748 v5.67 — Stock Brief: Insider (Form 4 über Yahoo), von Optionen eingepreiste Bewegung, X über Grok (xAI): get_insiders():6752 · implied_move():6780 · xai_key():6813 · _grok_prompt():6827 · _grok_text():6839 · _grok_fetch():6854 · _grok_job():6913 · grok_x():6926

## chart.py — 3.527 Zeilen · CHART_VERSION 5.68 · UI_VERSION 5.68
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1822 · world_clock():1836
- L1854 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1959 · session_radar():1973
- L1985 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2699 · semis_html():2704 · si_html():2709 · _ms_lt():2715 · _lt_ser():2723 · vix_data():2728 · vix_html():2775 · econ_html():3373 · _nokbd_sel():3446 · macro_available():3453 · macro_map():3457 · render_chart():3467 · check_alerts():3491 · alert_text():3525

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.68
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.68
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.68
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.68
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 5.68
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

