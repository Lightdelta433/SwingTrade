# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 14.650 Zeilen · APP_VERSION 5.59
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():189
- L197 Tasarım sabitleri
- L245 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():250 · _light_fig():262 · _time_x():276 · _smooth_pan():294 · plot():314 · picked_x():327 · table():342 · button():346 · toggle():350 · lmap():377 · H():382
- L391 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():397 · _qp():450 · _pl_v514():474 · _profile_of_session():492 · _profile_load():523 · _save_state():563 · link():658 · _consume():664 · anchor():685 · reorder_merge():693 · apply_move():705 · move_item():726
- L788 Biçim yardımcıları: safe_url():790 · esc():795 · tr():800 · pct():810 · chg():820 · ext_html():831 · ext_text():837 · ext_row():842 · px_when():847 · pdec():861 · money():871 · big():879 · col():892 · _av_ini():899 · avatar():904 · svg_spark():928 · src_chip():943 · badge():951 · seg():955 · step_head():980
- L986 Stil
- L2155 Grafikler: _layout():2157 · _rangebreaks():2167 · handle_chart_event():2197 · apply_pending_tf():2225 · render_big_chart():2234 · candle_label():2263 · price_chart():2271 · compute_tech():2304 · gauge():2330 · pivots():2345
- L2354 Üst bar + arama: render_search():2382 · theme_vars():2510 · theme_css():2524 · panel():2542 · notes_body():2548 · _notify_save():2580 · notify_settings():2595 · notify_pull():2685 · _pulse_live_impl():2722 · _tail_open():2744 · _chart_tail_body():2759 · account_body():2782 · render_sidebar():2833 · _ibkr_card():2860 · render_header():2902 · health_panel():2928
- L2945 BÖLÜM: PİYASALAR: range_controls():2947 · period_stats():2962
- L2977 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():2983 · _est_snapshot():2990 · earnings_card():2998 · _ecal_item():3101 · _ecal_slot():3132 · render_earnings_week():3144 · _next_earn_txt():3211 · render_chart_panel():3225 · grade_color():3315 · _grade_cached():3329 · _toggle_ind():3333 · render_tech():3338 · render_sr():3447 · news_link():3480 · news_rows():3489
- L3512 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3514 · list_event():3530 · _wl_set():3541 · watch_list_ui():3550 · _wl_resolve():3587 · _wl_pick():3610 · _wl_label():3626 · render_watchlist_compact():3631 · squarify():3681 · html_treemap():3724 · heat_color():3746 · render_sector_block():3751 · render_sector_map():3769 · _mv_cap_txt():3803 · _ipo_clean():3813 · _ipo_watch():3840 · render_movers():3857 · _toggle_wc():3942 · _world_clock_body():3947 · render_world_clock_block():3967 · _macro_fallback():3988 · _macro_section():4006 · _econ_section():4048 · _econ_mp():4071 · _econ_render():4078 · _econ_poll_impl():4095 · render_piyasalar():4119
- L4199 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4201 · value_bundle():4258 · vp_state():4368 · vp_kwargs():4449 · build_path():4479 · _vg_changed():4492 · _vg_reset():4508 · render_basis():4518 · value_cfg():4550 · _model_kwargs():4657 · fin_bar_chart():4661 · rgba():4679 · _clean():4687 · bar_fig():4691 · line_fig():4722 · eps_proj_fig():4742 · _scatter_pts():4772 · peer_scatter():4785 · fair_path_chart():4821 · quarter_bar_fig():4903 · _src_badge():4929 · render_quarters():4941 · _cell():5046 · _nm():5068 · _vmark():5073 · render_value():5084 · _vwave_svg():5148 · _vname_html():5168 · _brand_color():5180 · _full_name():5196 · render_value_head():5208 · _qv():5304
- L5316 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5327 · quarters_fig():5333 · _fy_tag():5387 · render_fund_quarters():5392 · _quarter_table():5451 · render_analyst_panel():5509 · _an_rating():5535 · _an_gauge():5543 · _an_chip():5567 · _an_cards():5574
- L5684 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5715 · _fd_close():5719 · _fd_year_cb():5729 · _fd_cat_cb():5739 · _fd_chg():5745 · fd_fig():5757 · render_fund_drill():5804 · render_value_fundamentals():5954 · _sc_chg():6019 · _fund_rest():6025 · fmt_count():6087 · _fy_label():6100 · render_revenue_mix():6107
- L6203 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6208 · _ms():6221 · _rnd():6229 · render_lt_semis():6237 · _si_options():6266 · _si_label():6276 · _si_fmt_sh():6281 · si_data():6289 · render_lt_short():6317 · render_lt_vix():6380 · _quote_box():6394 · render_lt_quote():6402 · render_longterm():6412
- L6481 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6484 · get_regime():6497 · _flt_reset():6508 · cond_editor():6517 · render_filter_editor():6542
- L6573 kayıtlı filtreler: flt_snapshot():6574 · apply_pending_filter():6581 · render_saved_filters():6601 · _seed_journal():6662 · opp_chart():6675
- L6695 YAPAY ZEKA TRADE FIRSATLARI: _pl():6715 · _plf():6719 · st_overlay():6724 · _bar_date():6806 · render_flow_box():6813 · _sbar():6890 · render_market_pulse():6896 · render_sentiment_box():6969 · _pulse_section():7079 · strat_legend():7089 · render_st_focus():7111 · state_style():7189
- L7207 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7314 · bt26_session():7326 · bt26_counts():7336 · bt26_count_line():7345 · bt26_tag():7357 · bt26_detail_html():7367 · render_bt_lessons():7386
- L7444 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7445 · run_ai_scan():7452 · run_strat_scan():7530 · run_ichi_scan():7567 · ai_chart():7603 · push_notes():7630 · strat_steps_html():7673 · conf_checks_html():7684 · render_ai_opps():7709 · _live_pc():7906 · _side_chip():7914 · _side_cell():7925 · render_ai_detail():7930
- L8034 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8045 · toast_later():8050 · flush_toasts():8055 · orders_check():8060 · _demo_sig():8076 · _orders_live_impl():8085 · demo_state():8112 · demo_resolve():8122 · demo_order():8142 · demo_limit():8195 · _log_col():8207 · _demo_actions():8213 · alloc_html():8279 · bot_profit_fig():8296 · _bot_when():8320 · _bots_body():8327 · render_bots_section():8472 · render_demo():8484 · px_step():8494 · result_line():8508 · sltp_inputs():8519 · _next_tp():8579 · orders_editor():8585 · _acct_opt():8631 · _demo_acc_cb():8635 · render_demo_accounts():8642 · _demo_create_form():8670 · _demo_manage():8697 · rc_resolve():8770 · rc_options():8789 · _san():8798 · _is_frac():8802 · risk_size():8807 · render_risk_calc():8830 · breach_html():8947 · _guard_keys():8963 · _guard_cb():8968 · pl_b():8981 · render_risk_panel():8994 · render_pending():9083 · _render_demo_body():9159
- L9513 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9519 · div_settings_ui():9530 · div_guide_html():9585 · div_breakdown_html():9602 · _yf_period():9637
- L9643 Pair Lab: pl_cfg():9650 · pl_pairs():9657 · run_pair_lab():9670 · run_pair_detail():9697 · _pl_token():9709 · _pl_run_cb():9713 · _pl_to_bot_cb():9720 · _pl_kpi_row():9727 · render_pair_lab():9748 · render_pair_detail():9896
- L9974 Momentum rotation: ro_cfg():9979 · ro_universe():9988 · run_rotation():9995 · _ro_to_bot_cb():10012 · render_rotation():10017 · _worker_chip():10161 · _bot_uni_txt():10173 · _bot_size_txt():10180 · _bot_extra_html():10188 · _bot_auto_name():10246 · _bot_size_box():10257 · _flt_card():10265 · render_bot_form():10280 · _bot_form_special():10380 · _bot_add():10450 · render_short():10461 · render_own_filter():10491 · render_journal():10689
- L10749 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10754 · _bt_quick_pick():10763 · _data_token():10769 · bt_cfg():10777 · _bt_xmin():10795 · _bt_reset():10801 · _bt_load():10811 · run_backtest():10844 · _bt_custom_rules():10865 · _bt_strategy_rules():10939 · _bt_strat_cb():11051 · _ichi_preset_cb():11058 · _bt_settings():11073 · _kpi():11132 · _bt_results():11137 · render_backtest():11381
- L11419 BÖLÜM: FOREX & HABERLER: _cal_sync():11424 · _cal_set():11428 · cal_currency_picker():11434 · render_calendar():11460 · render_forex():11535
- L11669 AKIŞ
- L11672 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11688 · _eb_wave():11822 · _entry_bg():11828 · _pw_norm():11865 · _pw_hash():11869 · _pw_check_raw():11875 · _pw_check():11886 · _same():11900 · _norm_email():11904 · _rec():11908 · _users_of():11914 · auth_store():11926 · auth_load():11957 · auth_user():11966 · _auth_write():11972 · auth_upsert():11992 · auth_remove():12014 · auth_save():12021 · owner_key():12026 · _temp_password():12034 · secrets_snippet():12038 · _auth_guard():12050 · _auth_locked():12055 · _auth_fail():12066 · _client_tag():12070 · auth_valid():12080 · is_owner():12101 · _sign_in():12105 · _auth_header():12163 · _auth_msg():12170 · _set_mode():12176 · _btn_link():12183 · _mask_email():12187 · _send_code():12192 · _where_hint():12213 · render_auth():12224 · _render_reset():12359 · _mail_temp_pw():12489 · users_admin():12503 · setup_status():12555 · imprint_html():12607 · render_footer():12646
- L12684 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12689 · _vault_when():12693 · _vault_sum_txt():12701 · _vault_check():12707 · browser_vault():12742 · render_vault_prompt():12783 · storage_line_html():12818 · _fx_loader():12988
- L13007 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13060 · _ai_strat_name():13068 · _ai_bot_kb():13078 · _ai_knowledge():13093 · _ai_looking():13107 · _ai_screen():13120 · _ai_chips():13133 · _ai_open():13160 · _ai_toggle():13166 · _ai_close():13170 · _ai_chip_cb():13174 · ai_explain():13181 · render_ai_launcher():13271 · _ai_md():13282 · _ai_msgs_html():13301 · ai_panel():13314 · main():13367 · _mon():13418 · vtype_choice():13425 · checks_html():13444 · cycle_fig():13456 · _eq_prices():13487 · _demo_eq_series():13501 · yield_fig():13514 · football_fig():13578 · debt_fig():13624 · timing_html():13642 · fair_value_html():13681 · _divst_live():13730 · _div_card():13758 · render_value_model():13773 · render_model_drivers():13907 · render_value_future():13987 · parse_peers():14256 · render_peer_editor():14265 · _quote_card():14305 · _is_fin():14330 · render_value_peers():14339 · render_value_cycle():14489 · render_value_quality():14595

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.59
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

## engine.py — 10.575 Zeilen · ENGINE_VERSION 5.59
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · cagr():2744 · yoy():2756 · sh_returns():2764 · fin_ratios():2806 · _share_chg():2836 · _money():2848 · _arrow():2859
- L2865 kalite skorları: piotroski():2866 · altman_z():2906 · consistency():2933
- L2966 değerleme: hist_eps_drop():2967 · value_path():2984 · value_sensitivity():3122 · dcf():3138 · reverse_dcf():3158 · pe_band():3180
- L3208 döngüsellik: _drawdowns():3209 · cyclicality():3234 · seasonality():3278
- L3299 değer notu: _score_band():3305 · value_grade():3315
- L3408 grafik serileri: pe_series():3409 · underwater():3430 · altman_contrib():3436 · _med():3502 · _pctl():3507 · _last_ok():3512 · _industry_type():3519 · class_metrics():3534 · _metric_scores():3562 · classify_company():3585
- L3654 iskonto oranı: capm():3655 · wacc_calc():3661 · _shares():3670 · _method():3677 · blend():3687 · _year_end_price():3725
- L3740 1) döngüsel & emtia: normalized_earnings():3741 · pb_roe():3776 · zigzag():3808 · _fy_end():3841 · cycle_timing():3853
- L3992 2) defansif: dividend_stats():3993 · ddm_two_stage():4054 · _trend():4067 · _row_check():4076 · defensive_models():4080 · _bn():4173
- L4183 3) büyüme teknolojisi: target_margin_dcf():4184 · reverse_target_dcf():4206 · ev_sales_regression():4227 · growth_models():4253 · recurring_checks():4312
- L4331 4) sermaye yoğun & donanım: roic_series():4332 · eva_value():4340 · hist_ev_ebitda():4360 · capital_models():4369 · cyclical_checks():4473
- L4501 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4503 · vol_ratio():4548 · price_gaps():4559 · tf_kind():4600 · _ib_row():4609 · _slope_word():4613 · _ma_row():4621 · _rsi_row():4639 · _macd_row():4656 · _stoch_row():4674 · _boll_row():4690 · _dir_row():4715 · _adx_row():4730 · _vol_row():4743 · _atr_row():4759 · _wt_row():4771 · _nw_row():4787 · _zones_row():4803 · _div_row():4830 · _vwap_row():4845 · indicator_board():4872
- L4972 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():4977 · _spread():4982 · quarter_path():5004
- L5140 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5146 · fiscal_quarters():5155 · _med_d():5312 · hist_rev_drop():5317 · hist_cagr():5328 · driver_hist():5336 · driver_trough():5428 · driver_margin_defaults():5436 · driver_defaults():5448 · driver_path():5474 · driver_sensitivity():5669 · setup_geometry():5695 · order_blocks():5771 · volume_spikes():5860 · bot_cfg():5935 · bot_signal_ai():5956 · bot_signal_filter():6000 · bot_slot():6022 · pair_slot():6030 · bot_size():6037 · bot_manage():6058 · ichi_bot_params():6211 · ichi_market_params():6216 · ichi_market_name():6225 · strat_params():6237 · strat_info():6274
- L6458 Doppelter Donchian: donchian_series():6459 · donchian_sim():6485 · _vx_at():6508 · strat_donchian():6520
- L6574 Flagge nach starkem Anstieg: _flag_at():6575 · strat_flag():6613
- L6666 Ichimoku (v5.1): ichimoku_series():6667 · ichi_kumo_ages():6684 · ichi_fresh_trigger():6700 · ichi_grade():6715 · ichi_age_text():6727 · _ichi_ok():6739 · _ichi_trend_ok():6749 · _ichi_bounce():6761 · _ichi_weekly_masks():6774 · _ichi_rule_masks():6797 · _ichi_rule_note():6813 · _ichi_classic():6827 · _ichi_staged_flags():6893 · _ichi_staged():6906 · strat_ichimoku():6988 · ichi_status():7016 · kijun_stop():7051 · cloud_stop():7067
- L7091 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7092 · wavetrend_series():7112 · _wt_cross_up():7123 · _wt_touch():7128 · _wt_sig_at():7132 · strat_wavetrend():7147
- L7191 plan, teyitler, skor: strat_plan():7192 · _weekly():7298 · _ck():7316 · check_15m():7325 · checks_score():7336 · strat_checks():7347 · _strat_score():7621 · strat_evaluate():7625 · strat_apply_15m():7655 · strat_summary():7667 · strat_fresh():7693 · bot_signal_strat():7705 · channel_stop():7777
- L7791 grafikte çizim: _steps():7792 · strategy_geometry():7802
- L8038 backtest: describe_strategy():8044 · _bt_ichi_staged():8091 · backtest_strategy():8216 · cmf():8461 · momentum():8470 · vw_macd():8475 · div_inds():8537 · div_ind_text():8543 · div_series():8554 · div_context():8588 · _div_at():8607 · div_scan():8676 · div_signal_at():8690 · div_pack():8710 · div_targets():8732 · _div_hit_rows():8746 · strat_divergence():8759 · div_many():8846 · div_ind_stats():8875 · pair_key():8995 · pair_parse():8999 · pair_cfg():9013 · eg_pvalue():9031 · _ols():9044 · adf_t():9054 · half_life():9074 · eg_test():9089 · _pair_idx():9103 · pair_frame():9112 · pair_zscore():9124 · pair_backtest():9154 · pair_verdict():9254 · pair_analyze():9285 · pair_rank_key():9319 · pair_signal_live():9328 · rot_cfg():9390 · rot_universe():9406 · rot_frame():9419 · rot_scores():9438 · rot_pick():9474 · _month_last():9491 · _rot_risk_on():9499 · rot_backtest():9509 · rot_rank():9600 · _first_ok():9648 · _clamp():9656 · _bitem():9660 · core_inputs():9665 · _mult():9754 · core_models():9769 · _in_band():9849 · merge_methods():9853 · value_label():9875
- L9887 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():9930 · yoy_weekly():9941 · _nearest():9964 · si_frame():9975 · si_kpis():10032 · _ts_naive():10068 · _split_factor():10073 · si_split_adjust():10082 · _anchor_curve():10125 · si_fill():10137
- L10223 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10255 · vol_regime():10263 · session_state():10308 · _et_index():10337 · c15_timing():10345 · bt26_plan():10385 · _bt_row():10415 · bt26_apply():10419

## mock_data.py — 6.563 Zeilen · DATA_VERSION 5.59
Daten: Yahoo / SEC / FINRA mit Cache, Testdaten ohne Internet
- L59 Önbellek: _degraded():61 · _ttl_cache():78 · _pmap():103 · _num():112 · _g():120
- L129 Sembol evreni: _build_names():294 · company_name():318 · company_sector():322 · logo_url():326 · logo_state():341 · _logo_probe():349 · logo_check():368 · _logo_pool():384 · _seed():392
- L397 Sentetik (mock) fiyat — yalnızca bilinen semboller, veri gelmezse: _syn_vol():409 · _synth():421
- L444 Düşük seviye çekiciler: _clean_ohlc():446 · _split_batch():466 · _download():493 · _batch_short():507 · _batch_long():512 · _split_map():516 · _div_map():526 · get_history_max():539 · get_history():556 · get_ohlc():575 · _synth_intraday():587 · get_intraday():618 · get_live_tail():646 · add_emas():686
- L695 Fiyat özetleri (toplu): _ts_in():707 · us_hours():717 · _prev_session():735 · _et_min_de():745 · ext_window():752 · live_window():770 · live_merge():786 · us_regular_open():813 · ext_eligible():820 · market_phase():829 · _ext_phase_of():848 · _batch_ext():868 · _batch_ext5():875 · _ext_pick():881 · get_ext_quotes():953 · _ext_raw():987 · get_ext():1005 · live_detail():1026 · get_quotes():1035 · _batch_live():1068 · get_live_quotes():1072 · get_quote():1098 · _mock_index_item():1109 · get_index_summary():1118
- L1137 Şirket / sembol detayı: _fi_get():1139 · _ts():1155 · _type_desc():1168 · _real_detail():1175 · _mock_detail():1249 · get_company_detail():1282
- L1295 Haberler (gerçek: yfinance) + başlık duyarlılığı: _sentiment():1304 · _age():1309 · _thumb_url():1320 · _parse_news_item():1331 · get_company_news():1366 · get_watchlist_news():1382 · _search_news():1396 · _top_score():1431 · _top_pick():1439 · get_forex_news():1459
- L1506 Ekonomik takvim (ForexFactory haftalık JSON → TradingEconomics → mock): tr_date_label():1528 · _calendar_all():1533 · _cal_tokens():1610 · cal_num():1617 · cal_eval():1630 · _tv_fmt():1644 · _tv_calendar():1659 · _attach_actuals():1694 · get_calendar_rows():1733
- L1782 Makro şerit, pariteler: _series_or_synth():1784 · get_macro_strip():1792 · fx_all():1814 · fx_pairs():1818 · fx_pair_for_symbol():1822 · fx_symbol():1827 · fx_meta():1831 · get_fx_list():1838 · get_fx_history():1850
- L1858 Sektörler: günlük performans, aylık performans, şirket ısı haritası: sector_by_etf():1860 · get_sector_performance():1864 · get_sector_month_perf():1871 · get_sector_constituents():1886
- L1901 Swing tarayıcı evreni + bilanço takvimi: get_universe_history():1904 · get_earnings_map():1923 · earnings_days():1943
- L1955 Top movers / losers (Yahoo tarayıcıları): _screen_quotes():1957 · _fallback_movers():1970 · get_top_movers():1977 · get_top_losers():1989 · _mv_queries():2016 · _mv_screen():2039 · _mv_trending():2059 · mv_region():2075 · _mv_row():2085 · _mv_fill_ext():2114 · _mv_mock_pool():2165 · get_mover_pool():2183 · mv_default_session():2213 · mv_live():2220 · rank_movers():2239 · get_movers():2270
- L2282 v5.3 — Bilanço takvimine her zaman eklenen büyük şirketler: earn_focus():2289
- L2296 Yaklaşan IPO'lar: _mock_ipos():2298 · get_upcoming_ipos():2312
- L2389 Fear & Greed (CNN): _fg_label():2391 · get_fear_greed():2410
- L2432 Ucuz şirketler (PEG / Forward PE) — Yahoo "undervalued_large_caps": get_value_stocks():2435
- L2493 Sembol arama (yerel + Yahoo Search): _local_type():2499 · search_symbols():2514
- L2544 Teşhis: get_data_health():2547 · _num_money():2576 · _nasdaq_screener():2592 · _snapshot_fallback():2607 · get_market_snapshot():2627 · get_daily_batch():2659 · get_intraday_batch():2680 · _rss_fetch():2709 · _rss_to_items():2741 · _yahoo_rss():2770 · _google_rss():2779 · _dedupe_news():2787
- L2798 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2800 · get_statements():2816 · _fiscal_year0():2835 · _pct_val():2848 · get_analyst():2856 · get_dividends():3021 · _div_disk():3071 · _yh_chart_month():3102 · get_yield_px():3130 · get_risk_free():3159 · peer_group():3173 · is_cyclical_industry():3181 · peer_universe():3186 · peer_source():3212 · get_peers():3226 · usd_rate():3259 · _okv():3296 · _info_safe():3304 · _px_for():3325 · _snap_cap():3342 · _val_from_info():3354 · _val_fill():3399 · get_valuation():3484 · _val_alt():3523 · _val_empty():3575 · _val_disk():3580 · peer_refill():3603 · get_valuations():3632 · sec_ua():3682 · sec_status():3686 · _sec_down():3691 · _sec_get():3697 · sec_pack():3721 · sec_unpack():3728 · _sec_mirror():3736 · sec_mirror():3748 · _sec_cik_map():3757 · sec_cik():3772 · _sec_filings():3782 · _local():3799 · sec_parse_instance():3803 · sec_parse_labels():3843 · _humanize():3877 · _sec_label():3889 · _days():3900 · sec_revenue_breakdown():3907 · sec_kpis():3978 · _sec_folder():4042 · _sec_filing_data():4047 · get_revenue_breakdown():4074 · _rev_breakdown_direct():4093
- L4145 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4148
- L4248 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4251 · _sec_instant_series():4392 · _sec_periods():4440 · get_sec_quarterly():4454 · _sec_facts_pack():4485 · get_av_quarterly():4553 · get_yf_quarterly_fin():4596 · _f_or_none():4650 · us_today():4655 · _nasdaq_earn_day():4659 · _finnhub_earn():4700 · earnings_week_start():4722 · get_earnings_week():4732 · _earn_scan():4751 · _yf_earn_dates():4763 · earnings_verdict():4785 · _earnings_info():4795 · get_earnings_info():4932 · uw_token():4972 · uw_status():4976 · _uw_get():4980 · get_uw_darkpool():5005 · text_sentiment():5099 · _mentions():5122 · _reddit_token():5139 · _reddit_posts():5156 · get_reddit_trending():5194 · _stocktwits():5218 · x_token():5247 · _gate_ok():5256 · _gate_fail():5261 · _gate_ok_reset():5268 · _gate_msg():5272 · _x_posts():5280 · finnhub_key():5315 · _finnhub_social():5319 · _score_posts():5371 · sentiment_label():5393 · hype_level():5399 · _social_sentiment():5414 · get_sentiment():5514 · sentiment_reset():5532 · news_text_score():5608 · news_type():5622 · _nitem():5634 · alphavantage_key():5646 · brave_key():5650 · _rss_news():5654 · _gated():5670 · _news_google():5688 · _news_yahoo():5694 · _news_sa():5699 · _news_nasdaq():5704 · _news_finnhub():5708 · _news_av():5729 · _brave_get():5763 · _brave_ts():5768 · _news_brave():5784 · _x_web():5800 · _sec_8k():5824 · get_wsb_top():5870 · get_stocktwits_trending():5889 · _news_scan():5908 · _news_pulse():5951 · get_news_pulse():5995 · _rate_score():6014 · hype_index():6019 · overall_sentiment():6092 · get_market_pulse():6107 · market_pulse_reset():6126 · _sec_ttm():6144 · _sec_annual():6184 · get_latest_basis():6198
- L6267 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6312 · _finra_sym():6329 · finra_rows():6333 · _finra_si():6351 · get_share_profile():6381 · si_settlements():6430 · _mock_si():6445 · get_short_interest():6462 · si_schedule():6495
- L6508 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6513 · _mock_vix_bars():6532 · get_vix():6551

## chart.py — 3.520 Zeilen · CHART_VERSION 5.59 · UI_VERSION 5.59
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1815 · world_clock():1829
- L1847 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1952 · session_radar():1966
- L1978 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2692 · semis_html():2697 · si_html():2702 · _ms_lt():2708 · _lt_ser():2716 · vix_data():2721 · vix_html():2768 · econ_html():3366 · _nokbd_sel():3439 · macro_available():3446 · macro_map():3450 · render_chart():3460 · check_alerts():3484 · alert_text():3518

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.59
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.59
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.59
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.59
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 468 Zeilen · AI_VERSION 5.59
Pulse AI (v5.59): Anbieter Gemini → Groq → OpenRouter mit Ausweichen, Sperrzeiten, Prompt, Glossar
- L42 yardımcılar: _key():43 · configured():51 · _cool():56 · _cooling():61 · status():66 · _err_text():76 · _retry_after():86 · _handle_fail():96 · _model_bad():111 · _mark_bad():115
- L120 model seçimi: _ver():121 · _gemini_models():126 · _groq_models():159 · _or_models():164
- L194 çağrılar: _call_gemini():195 · _call_openai():212 · _clean():230 · _try():237
- L276 kullanım sınırı: used_today():277 · _count():282
- L291 istem: system_prompt():300
- L317 sözlük: glossary():397
- L408 ana giriş: _norm_hist():409 · ask():424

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

