# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 12.921 Zeilen · APP_VERSION 5.31
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():77 · _reload_lock():84 · _stale_opt():89
- L130 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():132 · _boot_config():145 · _monitor_boot():179
- L187 Tasarım sabitleri
- L235 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():240 · _light_fig():252 · plot():266 · picked_x():278 · table():293 · button():297 · toggle():301 · lmap():328 · H():333
- L342 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():348 · _qp():401 · _pl_v514():425 · _profile_of_session():443 · _profile_load():474 · _save_state():514 · link():609 · _consume():615 · anchor():636 · reorder_merge():643 · apply_move():655 · move_item():676
- L738 Biçim yardımcıları: safe_url():740 · esc():745 · tr():750 · pct():760 · chg():770 · ext_html():781 · ext_text():787 · ext_row():792 · px_when():797 · pdec():811 · money():821 · big():829 · col():842 · _av_ini():849 · avatar():854 · svg_spark():878 · src_chip():893 · badge():901 · seg():905 · step_head():930
- L936 Stil
- L1953 Grafikler: _layout():1955 · _rangebreaks():1965 · handle_chart_event():1995 · apply_pending_tf():2023 · render_big_chart():2032 · candle_label():2061 · price_chart():2069 · compute_tech():2102 · gauge():2128 · pivots():2143
- L2152 Üst bar + arama: render_search():2180 · theme_vars():2308 · theme_css():2322 · panel():2340 · notes_body():2346 · _notify_save():2378 · notify_settings():2393 · notify_pull():2483 · _pulse_live_impl():2520 · account_body():2533 · render_sidebar():2584 · render_header():2611 · health_panel():2637
- L2654 BÖLÜM: PİYASALAR: range_controls():2656 · period_stats():2671
- L2686 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2692 · _est_snapshot():2699 · earnings_card():2707 · _ecal_item():2810 · _ecal_slot():2841 · render_earnings_week():2853 · _next_earn_txt():2920 · render_chart_panel():2934 · grade_color():3021 · _grade_cached():3035 · _toggle_ind():3039 · render_tech():3044 · render_sr():3136 · news_link():3169 · news_rows():3178
- L3201 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3203 · list_event():3219 · _wl_set():3230 · watch_list_ui():3239 · _wl_resolve():3276 · _wl_pick():3299 · _wl_label():3315 · render_watchlist_compact():3320 · squarify():3370 · html_treemap():3413 · heat_color():3435 · render_sector_block():3440 · render_sector_map():3458 · _mv_cap_txt():3492 · render_movers():3498 · _macro_fallback():3576 · _macro_section():3594 · _econ_section():3636 · _econ_mp():3659 · _econ_render():3666 · _econ_poll_impl():3683 · render_piyasalar():3707
- L3771 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():3773 · value_bundle():3823 · vp_state():3931 · vp_kwargs():4012 · build_path():4042 · _vg_changed():4055 · _vg_reset():4071 · render_basis():4081 · value_cfg():4113 · _model_kwargs():4220 · fin_bar_chart():4224 · rgba():4242 · _clean():4250 · bar_fig():4254 · line_fig():4285 · eps_proj_fig():4305 · peer_scatter():4335 · fair_path_chart():4376 · quarter_bar_fig():4458 · _src_badge():4484 · render_quarters():4496 · _cell():4601 · _nm():4621 · _vmark():4626 · render_value():4637 · render_value_head():4674 · _qv():4743
- L4755 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():4766 · quarters_fig():4772 · _fy_tag():4826 · render_fund_quarters():4831 · _quarter_table():4890 · render_analyst_panel():4948 · _an_rating():4975 · _an_gauge():4983 · _an_chip():5007 · _an_cards():5014
- L5124 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5155 · _fd_close():5159 · _fd_year_cb():5169 · _fd_cat_cb():5179 · _fd_chg():5185 · fd_fig():5197 · render_fund_drill():5244 · render_value_fundamentals():5394 · _sc_chg():5459 · _fund_rest():5465 · fmt_count():5510 · _fy_label():5523 · render_revenue_mix():5530
- L5624 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():5629 · _ms():5642 · _rnd():5650 · render_lt_semis():5658 · _si_options():5687 · _si_label():5697 · _si_fmt_sh():5702 · si_data():5710 · render_lt_short():5738 · render_lt_vix():5801 · _quote_box():5815 · render_lt_quote():5823 · render_longterm():5833
- L5888 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():5891 · get_regime():5904 · _flt_reset():5915 · cond_editor():5924 · render_filter_editor():5949
- L5980 kayıtlı filtreler: flt_snapshot():5981 · apply_pending_filter():5988 · render_saved_filters():6008 · _seed_journal():6069 · opp_chart():6082
- L6102 YAPAY ZEKA TRADE FIRSATLARI: _pl():6122 · _plf():6126 · st_overlay():6131 · _bar_date():6213 · render_flow_box():6220 · _sbar():6297 · render_market_pulse():6303 · render_sentiment_box():6376 · _pulse_section():6486 · strat_legend():6496 · render_st_focus():6518 · state_style():6596 · ai_token():6613 · run_ai_scan():6620 · run_strat_scan():6693 · run_ichi_scan():6725 · ai_chart():6761 · push_notes():6788 · strat_steps_html():6829 · conf_checks_html():6840 · render_ai_opps():6865 · _live_pc():7059 · _side_chip():7067 · _side_cell():7078 · render_ai_detail():7083
- L7176 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():7187 · toast_later():7192 · flush_toasts():7197 · orders_check():7202 · _demo_sig():7218 · _orders_live_impl():7227 · demo_state():7254 · demo_resolve():7264 · demo_order():7284 · demo_limit():7337 · _log_col():7349 · _demo_actions():7355 · alloc_html():7421 · bot_profit_fig():7438 · _bot_when():7462 · _bots_body():7469 · render_bots_section():7614 · render_demo():7626 · px_step():7636 · result_line():7650 · sltp_inputs():7661 · _next_tp():7721 · orders_editor():7727 · _acct_opt():7773 · _demo_acc_cb():7777 · render_demo_accounts():7784 · _demo_create_form():7812 · _demo_manage():7839 · rc_resolve():7912 · rc_options():7931 · _san():7940 · _is_frac():7944 · risk_size():7949 · render_risk_calc():7972 · breach_html():8089 · _guard_keys():8105 · _guard_cb():8110 · pl_b():8123 · render_risk_panel():8136 · render_pending():8225 · _render_demo_body():8301
- L8635 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():8641 · div_settings_ui():8652 · div_guide_html():8707 · div_breakdown_html():8724 · _yf_period():8759
- L8765 Pair Lab: pl_cfg():8772 · pl_pairs():8779 · run_pair_lab():8792 · run_pair_detail():8819 · _pl_token():8831 · _pl_run_cb():8835 · _pl_to_bot_cb():8842 · _pl_kpi_row():8849 · render_pair_lab():8870 · render_pair_detail():9018
- L9096 Momentum rotation: ro_cfg():9101 · ro_universe():9110 · run_rotation():9117 · _ro_to_bot_cb():9134 · render_rotation():9139 · _worker_chip():9283 · _bot_uni_txt():9295 · _bot_size_txt():9302 · _bot_extra_html():9310 · _bot_auto_name():9368 · _bot_size_box():9379 · _flt_card():9387 · render_bot_form():9402 · _bot_form_special():9502 · _bot_add():9572 · render_short():9583 · render_own_filter():9605 · render_journal():9803
- L9858 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():9863 · _bt_quick_pick():9872 · _data_token():9878 · bt_cfg():9886 · _bt_xmin():9904 · _bt_reset():9910 · _bt_load():9920 · run_backtest():9953 · _bt_custom_rules():9974 · _bt_strategy_rules():10048 · _bt_strat_cb():10160 · _ichi_preset_cb():10167 · _bt_settings():10182 · _kpi():10241 · _bt_results():10246 · render_backtest():10490
- L10528 BÖLÜM: FOREX & HABERLER: _cal_sync():10533 · _cal_set():10537 · cal_currency_picker():10543 · render_calendar():10569 · render_forex():10644
- L10778 AKIŞ
- L10781 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():10797 · _entry_bg():10856 · _pw_norm():10879 · _pw_hash():10883 · _pw_check_raw():10889 · _pw_check():10900 · _same():10914 · _norm_email():10918 · _rec():10922 · _users_of():10928 · auth_store():10940 · auth_load():10971 · auth_user():10980 · _auth_write():10986 · auth_upsert():11006 · auth_remove():11028 · auth_save():11035 · owner_key():11040 · _temp_password():11048 · secrets_snippet():11052 · _auth_guard():11064 · _auth_locked():11069 · _auth_fail():11080 · _client_tag():11084 · auth_valid():11094 · is_owner():11115 · _sign_in():11119 · _auth_header():11177 · _auth_msg():11184 · _set_mode():11190 · _btn_link():11197 · _mask_email():11201 · _send_code():11206 · _where_hint():11227 · render_auth():11238 · _render_reset():11373 · _mail_temp_pw():11503 · users_admin():11517 · setup_status():11569 · imprint_html():11621 · render_footer():11659
- L11697 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():11702 · _vault_when():11706 · _vault_sum_txt():11714 · _vault_check():11720 · browser_vault():11755 · render_vault_prompt():11796 · storage_line_html():11831 · main():11898 · _mon():11936 · vtype_choice():11943 · checks_html():11962 · cycle_fig():11974 · yield_fig():12004 · debt_fig():12042 · timing_html():12060 · fair_value_html():12099 · render_value_model():12144 · render_model_drivers():12248 · render_value_future():12328 · parse_peers():12597 · render_peer_editor():12606 · render_value_peers():12645 · render_value_cycle():12763 · render_value_quality():12863

## backend.py — 3.314 Zeilen · BACKEND_VERSION 5.31
Speicher (lokal / GitHub [pulse_store]), Logins, Profile, Demo-Konten, Bots, Monitor, Mails
- L1 Anfang: _flock():58 · _FileLock [class]:83 · configure():122
- L132 1) Kalıcı depo: store_mode():138 · store_status():143 · _gh():149 · _local_path():160 · _local_read():164 · _local_mtime():172 · _local_write():181 · _kv_load():197 · kv_get():234 · kv_loaded():249 · _gh_put():258 · _push_one():284 · kv_put():308 · kv_flush():333 · kv_flush_async():343
- L355 2) E-posta (SMTP · Gmail uygulama şifresi): mail_ready():357 · send_mail():362 · otp_issue():399 · otp_cancel():415 · otp_check():420
- L439 3) Push (ntfy): new_topic():441 · push_server():445 · send_push():449
- L470 Kullanıcı profilleri (izleme listesi, alarmlar, bildirim ayarları …): notify_prefs():477 · profiles():487 · profile_get():491 · profile_put():495 · profile_remove():510
- L518 v5.13 — Short-Interest-Verlauf dauerhaft (Long Term): si_merge():528
- L575 Bildirim kutusu + gönderim: _state():581 · _state_save():589 · _inbox_box():595 · inbox_since():603 · deliver():608 · notify_once():647
- L658 4) İzleyici: _fmt():665 · _money():672 · alert_hit():687 · check_prices():708 · earnings_summary():739 · check_earnings():772 · check_macro():842 · _engine():890 · inst_ccy():895 · fx_mult():911 · demo_new():926 · demo_clean_name():935 · _demo_all():941 · _demo_user():946 · _bot_v514():981 · _bot_v515():1007 · demo_user():1019
- L1024 v5.12 — Browser-Sicherung (localStorage): server_blank():1034 · _acct_pristine():1043 · demo_blankish():1052 · backup_weight():1063 · profile_weight():1072 · user_gen():1079 · _server_copy():1085 · _backup_trim():1095 · backup_blob():1105 · _email_h():1121 · backup_summary():1125 · server_summary():1134 · backup_check():1140 · backup_restore():1172 · demo_accounts():1194 · _demo_save_user():1208 · demo_get():1218 · demo_put():1224 · demo_edit():1239 · _name_taken():1249 · demo_create():1254 · demo_switch():1275 · demo_rename():1287 · demo_delete():1302 · demo_reset():1320 · pos_orders():1342 · demo_set_orders():1349 · _apply_plan():1408 · demo_trade():1423 · demo_value():1500 · demo_stats():1545 · demo_open_risk():1558 · guard_default():1577 · guard_cfg():1582 · guard_limit():1604 · guard_period_start():1612 · guard_status():1619 · guard_locked():1642 · guard_eval():1647 · guard_check():1675 · guard_set():1685 · pend_list():1738 · pend_syms():1742 · pend_add():1746 · pend_reserved():1802 · pend_free():1808 · pend_cancel():1813 · pend_hit():1825 · pend_check():1835 · sym_market():1906 · market_label():1919 · _fut_open():1923 · _day_hours():1937 · market_open():1949 · market_next_open():1962 · market_status():1988 · _eq_point():2003 · bot_new():2012 · rot_month():2053 · rot_due():2057 · bot_stats():2062 · us_session_open():2076 · _bars15():2081 · _real():2105
- L2109 v5.12 — Ichimoku-Stage + bestes Paar automatisch: ichi_auto_pick():2116 · _pairs_rank():2154 · pairs_auto_list():2183 · bots_collect():2208 · _bot_used():2456 · bots_apply():2469 · _leg_trade():2613 · _pairs_apply():2627 · _rot_apply():2754 · _exit_reason():2833 · trail_spec():2853 · has_orders():2864 · apply_exits():2871 · _live_hit():2924 · orders_tick():2960 · _run_hooks():3033 · bots_tick():3044 · _bots_tick_acct():3059 · check_buzz():3141 · monitor_tick():3181 · worker_beat():3218 · worker_info():3227 · run_worker():3234 · _loop():3266 · start_monitor():3294 · monitor_status():3308

## engine.py — 10.074 Zeilen · ENGINE_VERSION 5.31
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · fin_ratios():2764 · _share_chg():2794 · _money():2806 · _arrow():2817
- L2823 kalite skorları: piotroski():2824 · altman_z():2864 · consistency():2891
- L2924 değerleme: hist_eps_drop():2925 · value_path():2942 · value_sensitivity():3080 · dcf():3096 · reverse_dcf():3116 · pe_band():3138
- L3166 döngüsellik: _drawdowns():3167 · cyclicality():3192 · seasonality():3236
- L3257 değer notu: _score_band():3263 · value_grade():3273
- L3366 grafik serileri: pe_series():3367 · underwater():3388 · altman_contrib():3394 · _med():3460 · _pctl():3465 · _last_ok():3470 · _industry_type():3477 · class_metrics():3492 · _metric_scores():3520 · classify_company():3543
- L3612 iskonto oranı: capm():3613 · wacc_calc():3619 · _shares():3628 · _method():3635 · blend():3645 · _year_end_price():3665
- L3680 1) döngüsel & emtia: normalized_earnings():3681 · pb_roe():3716 · zigzag():3747 · _fy_end():3780 · cycle_timing():3792
- L3931 2) defansif: dividend_stats():3932 · ddm_two_stage():3983 · _trend():3996 · _row_check():4005 · defensive_models():4009 · _bn():4102
- L4112 3) büyüme teknolojisi: target_margin_dcf():4113 · reverse_target_dcf():4135 · ev_sales_regression():4156 · growth_models():4182 · recurring_checks():4241
- L4260 4) sermaye yoğun & donanım: roic_series():4261 · eva_value():4269 · hist_ev_ebitda():4289 · capital_models():4298 · cyclical_checks():4401
- L4429 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4431 · vol_ratio():4476 · price_gaps():4487 · tf_kind():4528 · _ib_row():4537 · _slope_word():4541 · _ma_row():4549 · _rsi_row():4567 · _macd_row():4584 · _stoch_row():4602 · _boll_row():4618 · _dir_row():4643 · _adx_row():4658 · _vol_row():4671 · _atr_row():4687 · _wt_row():4699 · _nw_row():4715 · _zones_row():4731 · _div_row():4758 · _vwap_row():4773 · indicator_board():4800
- L4900 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4905 · _spread():4910 · quarter_path():4932
- L5068 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5074 · fiscal_quarters():5083 · _med_d():5240 · hist_rev_drop():5245 · hist_cagr():5256 · driver_hist():5264 · driver_trough():5356 · driver_margin_defaults():5364 · driver_defaults():5376 · driver_path():5402 · driver_sensitivity():5597 · setup_geometry():5623 · order_blocks():5699 · volume_spikes():5788 · bot_cfg():5863 · bot_signal_ai():5884 · bot_signal_filter():5928 · bot_slot():5950 · pair_slot():5958 · bot_size():5965 · bot_manage():5986 · ichi_bot_params():6139 · ichi_market_params():6144 · ichi_market_name():6153 · strat_params():6165 · strat_info():6202
- L6361 Doppelter Donchian: donchian_series():6362 · donchian_sim():6388 · _vx_at():6411 · strat_donchian():6423
- L6477 Flagge nach starkem Anstieg: _flag_at():6478 · strat_flag():6516
- L6569 Ichimoku (v5.1): ichimoku_series():6570 · ichi_kumo_ages():6587 · ichi_fresh_trigger():6603 · ichi_grade():6618 · ichi_age_text():6630 · _ichi_ok():6642 · _ichi_trend_ok():6652 · _ichi_bounce():6664 · _ichi_weekly_masks():6677 · _ichi_rule_masks():6700 · _ichi_rule_note():6716 · _ichi_classic():6730 · _ichi_staged_flags():6796 · _ichi_staged():6809 · strat_ichimoku():6891 · ichi_status():6919 · kijun_stop():6954 · cloud_stop():6970
- L6994 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():6995 · wavetrend_series():7015 · _wt_cross_up():7026 · _wt_touch():7031 · _wt_sig_at():7035 · strat_wavetrend():7050
- L7094 plan, teyitler, skor: strat_plan():7095 · _weekly():7201 · _ck():7219 · check_15m():7228 · checks_score():7239 · strat_checks():7250 · _strat_score():7524 · strat_evaluate():7528 · strat_apply_15m():7558 · strat_summary():7570 · strat_fresh():7596 · bot_signal_strat():7608 · channel_stop():7680
- L7694 grafikte çizim: _steps():7695 · strategy_geometry():7705
- L7941 backtest: describe_strategy():7947 · _bt_ichi_staged():7994 · backtest_strategy():8119 · cmf():8364 · momentum():8373 · vw_macd():8378 · div_inds():8440 · div_ind_text():8446 · div_series():8457 · div_context():8491 · _div_at():8510 · div_scan():8579 · div_signal_at():8593 · div_pack():8613 · div_targets():8635 · _div_hit_rows():8649 · strat_divergence():8662 · div_many():8749 · div_ind_stats():8778 · pair_key():8898 · pair_parse():8902 · pair_cfg():8916 · eg_pvalue():8934 · _ols():8947 · adf_t():8957 · half_life():8977 · eg_test():8992 · _pair_idx():9006 · pair_frame():9015 · pair_zscore():9027 · pair_backtest():9057 · pair_verdict():9157 · pair_analyze():9188 · pair_rank_key():9222 · pair_signal_live():9231 · rot_cfg():9293 · rot_universe():9309 · rot_frame():9322 · rot_scores():9341 · rot_pick():9377 · _month_last():9394 · _rot_risk_on():9402 · rot_backtest():9412 · rot_rank():9503 · _first_ok():9550 · _clamp():9558 · _bitem():9562 · core_inputs():9567 · _mult():9640 · core_models():9655 · _in_band():9703 · merge_methods():9707 · value_label():9729
- L9741 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9784 · yoy_weekly():9795 · _nearest():9818 · si_frame():9829 · si_kpis():9886 · _ts_naive():9922 · _split_factor():9927 · si_split_adjust():9936 · _anchor_curve():9979 · si_fill():9991

## mock_data.py — 6.236 Zeilen · DATA_VERSION 5.31
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():76 · _pmap():101 · _num():110 · _g():118
- L127 Sembol evreni: _build_names():292 · company_name():316 · company_sector():320 · logo_url():324 · logo_state():339 · _logo_probe():347 · logo_check():366 · _logo_pool():382 · _seed():390
- L395 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():407 · _synth():419
- L442 Düşük seviye çekiciler: _clean_ohlc():444 · _split_batch():464 · _download():491 · _batch_short():505 · _batch_long():510 · _split_map():514 · get_history_max():525 · get_history():541 · get_ohlc():560 · _synth_intraday():572 · get_intraday():603 · add_emas():622
- L631 Fiyat özetleri (toplu): _ts_in():643 · us_hours():653 · _prev_session():671 · _et_min_de():681 · ext_window():688 · live_window():706 · live_merge():722 · us_regular_open():749 · ext_eligible():756 · market_phase():765 · _ext_phase_of():784 · _batch_ext():804 · _batch_ext5():811 · _ext_pick():817 · get_ext_quotes():889 · _ext_raw():923 · get_ext():941 · live_detail():962 · get_quotes():971 · _batch_live():1004 · get_live_quotes():1008 · get_quote():1034 · _mock_index_item():1045 · get_index_summary():1054
- L1073 Şirket / sembol detayı: _fi_get():1075 · _ts():1091 · _type_desc():1104 · _real_detail():1111 · _mock_detail():1185 · get_company_detail():1218
- L1231 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1240 · _age():1245 · _thumb_url():1256 · _parse_news_item():1267 · get_company_news():1302 · get_watchlist_news():1318 · _search_news():1332 · _top_score():1367 · _top_pick():1375 · get_forex_news():1395
- L1442 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1464 · _calendar_all():1469 · _cal_tokens():1546 · cal_num():1553 · cal_eval():1566 · _tv_fmt():1580 · _tv_calendar():1595 · _attach_actuals():1630 · get_calendar_rows():1669
- L1718 Makro şerit, pariteler: _series_or_synth():1720 · get_macro_strip():1728 · fx_all():1750 · fx_pairs():1754 · fx_pair_for_symbol():1758 · fx_symbol():1763 · fx_meta():1767 · get_fx_list():1774 · get_fx_history():1786
- L1794 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1796 · get_sector_performance():1800 · get_sector_month_perf():1807 · get_sector_constituents():1822
- L1837 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1840 · get_earnings_map():1859 · earnings_days():1879
- L1891 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1893 · _fallback_movers():1906 · get_top_movers():1913 · get_top_losers():1925 · _mv_queries():1952 · _mv_screen():1975 · _mv_trending():1995 · mv_region():2011 · _mv_row():2021 · _mv_fill_ext():2050 · _mv_mock_pool():2101 · get_mover_pool():2119 · mv_default_session():2149 · mv_live():2156 · rank_movers():2175 · get_movers():2206
- L2218 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2225
- L2232 Yaklaşan IPO'lar: _mock_ipos():2234 · get_upcoming_ipos():2248
- L2294 Fear & Greed (CNN): _fg_label():2296 · get_fear_greed():2312
- L2334 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2337
- L2378 Sembol arama (yerel + Yahoo Search): _local_type():2384 · search_symbols():2399
- L2429 Teşhis: get_data_health():2432 · _num_money():2461 · _nasdaq_screener():2477 · _snapshot_fallback():2492 · get_market_snapshot():2512 · get_daily_batch():2544 · get_intraday_batch():2565 · _rss_fetch():2594 · _rss_to_items():2626 · _yahoo_rss():2655 · _google_rss():2664 · _dedupe_news():2672
- L2683 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2685 · get_statements():2701 · _fiscal_year0():2720 · _pct_val():2733 · get_analyst():2741 · get_dividends():2906 · get_risk_free():2919 · peer_group():2933 · is_cyclical_industry():2941 · peer_universe():2946 · peer_source():2972 · get_peers():2986 · usd_rate():3019 · _okv():3056 · _info_safe():3064 · _px_for():3085 · _snap_cap():3102 · _val_from_info():3114 · _val_fill():3156 · get_valuation():3236 · _val_alt():3273 · get_valuations():3314 · sec_ua():3364 · sec_status():3368 · _sec_down():3373 · _sec_get():3379 · sec_pack():3403 · sec_unpack():3410 · _sec_mirror():3418 · sec_mirror():3430 · _sec_cik_map():3439 · sec_cik():3454 · _sec_filings():3464 · _local():3481 · sec_parse_instance():3485 · sec_parse_labels():3525 · _humanize():3559 · _sec_label():3571 · _days():3582 · sec_revenue_breakdown():3589 · sec_kpis():3660 · _sec_folder():3724 · _sec_filing_data():3729 · get_revenue_breakdown():3756 · _rev_breakdown_direct():3775
- L3827 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():3830
- L3930 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():3933 · _sec_instant_series():4070 · _sec_periods():4118 · get_sec_quarterly():4132 · _sec_facts_pack():4163 · get_av_quarterly():4231 · get_yf_quarterly_fin():4274 · _f_or_none():4328 · us_today():4333 · _nasdaq_earn_day():4337 · _finnhub_earn():4378 · earnings_week_start():4400 · get_earnings_week():4410 · _earn_scan():4429 · _yf_earn_dates():4441 · earnings_verdict():4463 · _earnings_info():4473 · get_earnings_info():4610 · uw_token():4650 · uw_status():4654 · _uw_get():4658 · get_uw_darkpool():4683 · text_sentiment():4777 · _mentions():4800 · _reddit_token():4817 · _reddit_posts():4834 · get_reddit_trending():4872 · _stocktwits():4896 · x_token():4925 · _gate_ok():4934 · _gate_fail():4939 · _gate_ok_reset():4946 · _gate_msg():4950 · _x_posts():4958 · finnhub_key():4993 · _finnhub_social():4997 · _score_posts():5049 · sentiment_label():5071 · hype_level():5077 · _social_sentiment():5092 · get_sentiment():5192 · sentiment_reset():5210 · news_text_score():5286 · news_type():5300 · _nitem():5312 · alphavantage_key():5324 · brave_key():5328 · _rss_news():5332 · _gated():5348 · _news_google():5366 · _news_yahoo():5372 · _news_sa():5377 · _news_nasdaq():5382 · _news_finnhub():5386 · _news_av():5407 · _brave_get():5441 · _brave_ts():5446 · _news_brave():5462 · _x_web():5478 · _sec_8k():5502 · get_wsb_top():5548 · get_stocktwits_trending():5567 · _news_scan():5586 · _news_pulse():5629 · get_news_pulse():5673 · _rate_score():5692 · hype_index():5697 · overall_sentiment():5770 · get_market_pulse():5785 · market_pulse_reset():5804 · _sec_ttm():5822 · _sec_annual():5862 · get_latest_basis():5876
- L5940 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():5985 · _finra_sym():6002 · finra_rows():6006 · _finra_si():6024 · get_share_profile():6054 · si_settlements():6103 · _mock_si():6118 · get_short_interest():6135 · si_schedule():6168
- L6181 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6186 · _mock_vix_bars():6205 · get_vix():6224

## chart.py — 2.735 Zeilen · CHART_VERSION 5.31 · UI_VERSION 5.31
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():1909 · semis_html():1914 · si_html():1919 · _ms_lt():1925 · _lt_ser():1933 · vix_data():1938 · vix_html():1985 · econ_html():2581 · _nokbd_sel():2654 · macro_available():2661 · macro_map():2665 · render_chart():2675 · check_alerts():2699 · alert_text():2733

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.31
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.31
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.31
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 184 Zeilen · BROKER_VERSION 5.31
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · install():177

## backtest_app.py — 743 Zeilen
Backtest Lab — eigene Streamlit-App (Oberfläche); Rechnen in btlab/
- L88 Speicher, Daten, Zugang: _secret():89 · get_store():97 · _yahoo():105 · CachedYahoo [class]:109 · get_source():119 · gate():126
- L140 Formatierung: fmt():141 · cls():153 · badge():163
- L169 Formular: _opt():170 · _decimals():177 · group_inputs():182 · form():207 · _load_rec_cached():308 · load_rec():313 · ledger_df():319
- L327 Ergebnisse: metrics_table():328 · equity_chart():353 · dd_chart():365 · regime_tables():379 · trade_log():429 · hold_tab():446 · _chart_payload():500 · chart_tab():504 · model_note():532 · show_result():544 · run_now():637 · intro():653 · history_view():672 · run_picker():690 · main():717

## btlab/config.py — 533 Zeilen
Backtest Lab: Einstellungen, Optionen, Ein-Änderung-Regel (diff)
- L1 Anfang: _c():40 · _n():45 · _i():50
- L54 strateji parametreleri (engine sınırlarıyla aynı)
- L113 filtreler
- L180 çıkışlar: strat_label():267 · spec_of():271 · field():275 · is_crypto():285 · visible():293 · _cast():309 · _num():325 · norm_group():333 · _compat():353 · default_cfg():378 · normalize():388 · clean_tickers():412 · flatten():421 · diff():434 · primary():445 · describe():465 · nice_key():473 · fmt_num():479 · nice_val():486 · cfg_hash():504 · _active():509 · summary():522

## btlab/universe.py — 193 Zeilen
Backtest Lab: Universen (S&P 500 / Nasdaq-100 historisch, Russell 2000, Krypto, eigene Liste)
- L1 Anfang: yahoo_sym():39 · _get():43 · _flat_cols():50 · parse_constituents():56 · parse_changes():63 · reconstruct():82 · is_member():97 · parse_iwm():107 · _cached():121 · resolve():130 · _done():188

## btlab/data.py — 129 Zeilen
Backtest Lab: Kursdaten (Yahoo / Pickle), Fingerabdruck
- L1 Anfang: clean():16 · PickleSource [class]:37 · YahooSource [class]:69 · fingerprint():108 · calendar():117 · realized_vol():126

## btlab/strategies.py — 330 Zeilen
Backtest Lab: Signale 1:1 aus engine.py (Gen.at), Pattern breakout (AIGen)
- L1 Anfang: strat_params():21 · make():48 · _Base [class]:54 · Gen [class]:106 · AIGen [class]:248 · asof_true():301 · plan():309

## btlab/exits.py — 275 Zeilen
Backtest Lab: Ausstiegsmotor (Strategie-Standard + Stop / Ziel / Trailing / Zeit)
- L1 Anfang: _ok():23 · simulate():27 · _g():219 · _trail_name():226 · why_text():245

## btlab/filters.py — 195 Zeilen
Backtest Lab: Marktregime (nur Vergangenheitsdaten) und Einstiegsfilter
- L1 Anfang: hysteresis():16 · Market [class]:33 · allow():128 · vol_scale():188

## btlab/sim.py — 419 Zeilen
Backtest Lab: ein Lauf (Universum → Daten → Signale → Filter → Ausstieg → Kennzahlen → Regime)
- L1 Anfang: _gen():34 · _noop():48 · run():52 · _trade():266 · trades_frame():338 · _checks():345 · _warnings():374 · _seal():386 · verdict():398

## btlab/metrics.py — 242 Zeilen
Backtest Lab: Kennzahlen, Portfoliomodell, Deflated Sharpe
- L1 Anfang: norm_cdf():23 · norm_ppf():27 · daily_book():55 · _unit_path():95 · risk_returns():123 · side_returns():162 · returns():176 · kpis():181 · exposure():215 · deflated_sharpe():228

## btlab/regime.py — 232 Zeilen
Backtest Lab: Regime-Analyse, Ex-post-Bärenphasen, Vorschläge (je eine Änderung)
- L1 Anfang: expost_phases():20 · detection_lag():51 · _pf():65 · matrix():70 · gap_stats():94 · _row():111 · suggestions():118 · bull_bear_table():221

## btlab/checks.py — 152 Zeilen
Backtest Lab: Lookahead-Test (abgeschnittene Daten), Ausführung, Daten, Stichprobe
- L1 Anfang: _same():19 · lookahead_signals():32 · _brief():61 · lookahead_market():68 · execution():98 · data_quality():121 · sample_size():136 · market_builder():143

## btlab/chartdata.py — 402 Zeilen
Backtest Lab: Trade-Chart-Daten (Indikatoren, Filterstreifen, Trades, Stop-Verlauf) → assets/
- L1 Anfang: _fin():28 · _r():35 · _s():39 · _Win [class]:44 · _labels():63 · _stock_state():70 · _decimals():81 · _indicators():86 · _shapes():185 · build():219 · chart_height():384 · html():389 · frame_height():399

## btlab/store.py — 355 Zeilen
Backtest Lab: Speicher (lokal / GitHub btlab/), ledger.csv, LAB_NOTES.md
- L1 Anfang: _jsonable():30 · ledger_row():47 · _csv():68 · _dev_only():72 · hold_bytes():79 · hold_load():89 · _Base [class]:97 · LocalStore [class]:189 · GitHubStore [class]:217 · _f():288 · _num():300 · hold_txt():308 · _effect():317 · notes():327

## btlab/cli.py — 142 Zeilen
Backtest Lab: Kommandozeile für Claude
- L1 Anfang: _store():24 · _set():38 · main():53

