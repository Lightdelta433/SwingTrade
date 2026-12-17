# Pulse — Code-Karte (automatisch erzeugt)

Erzeugt mit `python tools/codemap.py`. Zeilennummern gelten genau für diesen Stand — nach jeder Änderung neu erzeugen.

So benutzen: Erst hier die Stelle suchen, dann gezielt lesen (`grep -n`, `sed -n 'A,Bp'`). Ganze Dateien nicht komplett lesen.

## app.py — 14.794 Zeilen · APP_VERSION 5.62
Streamlit-Oberfläche: Seiten, Panels, Bots, Login, Profil, Browser-Sicherung
Seiten (main): Markets → render_piyasalar · Valuation → render_value · Long Term → render_longterm · Short Term → render_short · Demo → render_demo · Backtest → render_backtest · Forex & News → render_forex
- L1 Anfang: _mod_versions():82 · _reload_lock():89 · _stale_opt():94
- L136 Ayarlar (Streamlit Secrets / ortam değişkenleri) → backend + veri katmanı: _sec():138 · _boot_config():151 · _monitor_boot():189
- L197 Tasarım sabitleri
- L245 Streamlit sürüm uyumluluğu (use_container_width → width="stretch"): _wkw():250 · _light_fig():262 · _time_x():276 · _smooth_pan():294 · plot():314 · picked_x():327 · table():342 · button():346 · toggle():350 · lmap():377 · H():382 · _ai_cap_add():400
- L413 Kalıcı durum (link tıklamalarında kaybolmasın) + query param: _store():419 · _qp():472 · _pl_v514():496 · _profile_of_session():514 · _profile_load():545 · _save_state():585 · link():680 · _consume():686 · anchor():707 · reorder_merge():715 · apply_move():727 · move_item():748
- L810 Biçim yardımcıları: safe_url():812 · esc():817 · tr():822 · pct():832 · chg():842 · ext_html():853 · ext_text():859 · ext_row():864 · px_when():869 · pdec():883 · money():893 · big():901 · col():914 · _av_ini():921 · avatar():926 · svg_spark():950 · src_chip():965 · badge():973 · seg():977 · step_head():1002
- L1008 Stil
- L2177 Grafikler: _layout():2179 · _rangebreaks():2189 · handle_chart_event():2219 · apply_pending_tf():2247 · render_big_chart():2256 · candle_label():2285 · price_chart():2293 · compute_tech():2326 · gauge():2352 · pivots():2367
- L2376 Üst bar + arama: render_search():2404 · theme_vars():2532 · theme_css():2546 · panel():2564 · notes_body():2570 · _notify_save():2602 · notify_settings():2617 · notify_pull():2707 · _pulse_live_impl():2744 · _tail_open():2766 · _chart_tail_body():2781 · account_body():2804 · render_sidebar():2855 · _ibkr_card():2882 · render_header():2924 · health_panel():2950
- L2967 BÖLÜM: PİYASALAR: range_controls():2969 · period_stats():2984
- L2999 v4.0 — Bilanço (earnings): şirket özetindeki kart + haftalık takvim: _eday():3005 · _est_snapshot():3012 · earnings_card():3020 · _ecal_item():3123 · _ecal_slot():3154 · render_earnings_week():3166 · _next_earn_txt():3233 · render_chart_panel():3247 · grade_color():3337 · _grade_cached():3351 · _toggle_ind():3355 · render_tech():3360 · render_sr():3469 · news_link():3502 · news_rows():3511
- L3534 v4.8 — izleme listelerinde özel sıralama (sürükle-bırak + ↑ / ↓), kalıcı: av_parts():3536 · list_event():3552 · _wl_set():3563 · watch_list_ui():3572 · _wl_resolve():3609 · _wl_pick():3632 · _wl_label():3648 · render_watchlist_compact():3653 · squarify():3703 · html_treemap():3746 · heat_color():3768 · render_sector_block():3773 · render_sector_map():3791 · _mv_cap_txt():3825 · _ipo_clean():3835 · _ipo_watch():3862 · render_movers():3879 · _toggle_wc():3964 · _world_clock_body():3969 · render_world_clock_block():3989 · _macro_fallback():4010 · _macro_section():4028 · _econ_section():4070 · _econ_mp():4093 · _econ_render():4100 · _econ_poll_impl():4117 · render_piyasalar():4141
- L4221 BÖLÜM: DEĞER ANALİZİ: _fill_self_vals():4223 · value_bundle():4280 · _eps_last_chain():4390 · vp_state():4440 · vp_kwargs():4521 · build_path():4551 · _vg_changed():4564 · _vg_reset():4580 · render_basis():4590 · value_cfg():4622 · _model_kwargs():4729 · fin_bar_chart():4733 · rgba():4751 · _clean():4759 · bar_fig():4763 · line_fig():4794 · eps_proj_fig():4814 · _scatter_pts():4844 · peer_scatter():4857 · fair_path_chart():4893 · quarter_bar_fig():4975 · _src_badge():5001 · render_quarters():5013 · _cell():5118 · _nm():5140 · _vmark():5145 · render_value():5156 · _vwave_svg():5220 · _vname_html():5240 · _brand_color():5252 · _full_name():5268 · render_value_head():5280 · _qv():5376
- L5388 v4.1 çeyrek sonuçları (çok yıllı grafik): quarter_rows():5399 · quarters_fig():5405 · _fy_tag():5459 · render_fund_quarters():5464 · _quarter_table():5523 · render_analyst_panel():5581 · _an_rating():5607 · _an_gauge():5615 · _an_chip():5639 · _an_cards():5646
- L5756 v4.2 Fundamentals: çeyrek detayı (drill-down): _fd_key():5787 · _fd_close():5791 · _fd_year_cb():5801 · _fd_cat_cb():5811 · _fd_chg():5817 · fd_fig():5829 · render_fund_drill():5876 · render_value_fundamentals():6026 · _sc_chg():6101 · _fund_rest():6107 · fmt_count():6173 · _fy_label():6186 · render_revenue_mix():6193
- L6289 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) · Short Interest (FINRA): _lt_colors():6294 · _ms():6307 · _rnd():6315 · render_lt_semis():6323 · _si_options():6352 · _si_label():6362 · _si_fmt_sh():6367 · si_data():6375 · render_lt_short():6403 · render_lt_vix():6466 · _quote_box():6480 · render_lt_quote():6488 · render_longterm():6498
- L6567 BÖLÜM: SHORT TERM (Swing & Kısa Vade): run_scan():6570 · get_regime():6583 · _flt_reset():6594 · cond_editor():6603 · render_filter_editor():6628
- L6659 kayıtlı filtreler: flt_snapshot():6660 · apply_pending_filter():6667 · render_saved_filters():6687 · _seed_journal():6748 · opp_chart():6761
- L6781 YAPAY ZEKA TRADE FIRSATLARI: _pl():6801 · _plf():6805 · st_overlay():6810 · _bar_date():6892 · render_flow_box():6899 · _sbar():6976 · render_market_pulse():6982 · render_sentiment_box():7055 · _pulse_section():7165 · strat_legend():7175 · render_st_focus():7197 · state_style():7275
- L7293 v5.58 — Backtest-Regeln 2026/27 (Auswertung von 11 Studien) · nur Scanner, Plan und Journal; Bots unverändert: bt26_context():7400 · bt26_session():7412 · bt26_counts():7422 · bt26_count_line():7431 · bt26_tag():7443 · bt26_detail_html():7453 · render_bt_lessons():7472
- L7530 YAPAY ZEKA TRADE FIRSATLARI (devamı): tarama + liste: ai_token():7531 · run_ai_scan():7538 · run_strat_scan():7616 · run_ichi_scan():7653 · ai_chart():7689 · push_notes():7716 · strat_steps_html():7759 · conf_checks_html():7770 · render_ai_opps():7795 · _live_pc():7992 · _side_chip():8000 · _side_cell():8011 · render_ai_detail():8016
- L8120 v4.3 — Demo hesabı (kâğıt işlem) + otomatik işlem botları: _me():8131 · toast_later():8136 · flush_toasts():8141 · orders_check():8146 · _demo_sig():8162 · _orders_live_impl():8171 · demo_state():8198 · demo_resolve():8208 · demo_order():8228 · demo_limit():8281 · _log_col():8293 · _demo_actions():8299 · alloc_html():8365 · bot_profit_fig():8382 · _bot_when():8406 · _bots_body():8413 · render_bots_section():8558 · render_demo():8570 · px_step():8580 · result_line():8594 · sltp_inputs():8605 · _next_tp():8665 · orders_editor():8671 · _acct_opt():8717 · _demo_acc_cb():8721 · render_demo_accounts():8728 · _demo_create_form():8756 · _demo_manage():8783 · rc_resolve():8856 · rc_options():8875 · _san():8884 · _is_frac():8888 · risk_size():8893 · render_risk_calc():8916 · breach_html():9033 · _guard_keys():9049 · _guard_cb():9054 · pl_b():9067 · render_risk_panel():9080 · render_pending():9169 · _render_demo_body():9245
- L9599 v5.8 — ÇOKLU İNDİKATÖR UYUMSUZLUĞU · PAIR LAB · MOMENTUM ROTASYONU: div_params():9605 · div_settings_ui():9616 · div_guide_html():9671 · div_breakdown_html():9688 · _yf_period():9723
- L9729 Pair Lab: pl_cfg():9736 · pl_pairs():9743 · run_pair_lab():9756 · run_pair_detail():9783 · _pl_token():9795 · _pl_run_cb():9799 · _pl_to_bot_cb():9806 · _pl_kpi_row():9813 · render_pair_lab():9834 · render_pair_detail():9982
- L10060 Momentum rotation: ro_cfg():10065 · ro_universe():10074 · run_rotation():10081 · _ro_to_bot_cb():10098 · render_rotation():10103 · _worker_chip():10247 · _bot_uni_txt():10259 · _bot_size_txt():10266 · _bot_extra_html():10274 · _bot_auto_name():10332 · _bot_size_box():10343 · _flt_card():10351 · render_bot_form():10366 · _bot_form_special():10466 · _bot_add():10536 · render_short():10547 · render_own_filter():10577 · render_journal():10775
- L10835 BÖLÜM: BACKTEST (Strateji Laboratuvarı): bt_symbol():10840 · _bt_quick_pick():10849 · _data_token():10855 · bt_cfg():10863 · _bt_xmin():10881 · _bt_reset():10887 · _bt_load():10897 · run_backtest():10930 · _bt_custom_rules():10951 · _bt_strategy_rules():11025 · _bt_strat_cb():11137 · _ichi_preset_cb():11144 · _bt_settings():11159 · _kpi():11218 · _bt_results():11223 · render_backtest():11467
- L11505 BÖLÜM: FOREX & HABERLER: _cal_sync():11510 · _cal_set():11514 · cal_currency_picker():11520 · render_calendar():11546 · render_forex():11621
- L11755 AKIŞ
- L11758 GİRİŞ EKRANI (Pulse — App Entry tasarımı) · şimdilik her e-posta / şifre kabul edilir: _ecss():11774 · _eb_wave():11908 · _entry_bg():11914 · _pw_norm():11951 · _pw_hash():11955 · _pw_check_raw():11961 · _pw_check():11972 · _same():11986 · _norm_email():11990 · _rec():11994 · _users_of():12000 · auth_store():12012 · auth_load():12043 · auth_user():12052 · _auth_write():12058 · auth_upsert():12078 · auth_remove():12100 · auth_save():12107 · owner_key():12112 · _temp_password():12120 · secrets_snippet():12124 · _auth_guard():12136 · _auth_locked():12141 · _auth_fail():12152 · _client_tag():12156 · auth_valid():12166 · is_owner():12187 · _sign_in():12191 · _auth_header():12249 · _auth_msg():12256 · _set_mode():12262 · _btn_link():12269 · _mask_email():12273 · _send_code():12278 · _where_hint():12299 · render_auth():12310 · _render_reset():12445 · _mail_temp_pw():12575 · users_admin():12589 · setup_status():12641 · imprint_html():12693 · render_footer():12732
- L12770 v5.12 — Dauerhaft speichern: Server (+ GitHub-Datenspeicher) und Browser-Sicherung: _vault_ns():12775 · _vault_when():12779 · _vault_sum_txt():12787 · _vault_check():12793 · browser_vault():12828 · render_vault_prompt():12869 · storage_line_html():12904 · _fx_loader():13074
- L13093 v5.59 — Pulse AI asistanı: sol menüden açılan panel (ai_help.py: Gemini → Groq → OpenRouter → sözlük): ai_note():13146 · _ai_strat_name():13154 · _ai_bot_kb():13164 · _ai_knowledge():13179 · _ai_looking():13193 · _ai_words():13222 · _ai_screen():13235 · _ai_chips():13282 · _ai_open():13309 · _ai_toggle():13315 · _ai_close():13319 · _ai_chip_cb():13323 · ai_explain():13330 · render_ai_launcher():13420 · _ai_md():13431 · _ai_msgs_html():13450 · ai_panel():13463 · main():13518 · _mon():13572 · vtype_choice():13579 · checks_html():13598 · cycle_fig():13610 · _eq_prices():13641 · _demo_eq_series():13655 · yield_fig():13668 · debt_fig():13732 · timing_html():13750 · fair_value_html():13789 · _divst_live():13838 · _div_card():13866 · render_value_model():13881 · render_model_drivers():14012 · render_value_future():14092 · _dcf_card():14326 · _value_future_tail():14365 · parse_peers():14387 · render_peer_editor():14396 · _quote_card():14436 · _is_fin():14461 · render_value_peers():14470 · render_value_cycle():14620 · render_value_quality():14739

## backend.py — 3.401 Zeilen · BACKEND_VERSION 5.63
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

## engine.py — 10.778 Zeilen · ENGINE_VERSION 5.63
Rechnen: Indikatoren, Muster, Strategien, Bot-Regeln, Backtests, Bewertung, Long-Term-Daten
- L29 Biçim yardımcısı (Türkçe sayı): fmt_num():31 · _last():48 · _ok():56
- L61 Temel indikatör serileri: sma():63 · ema():68 · rsi():73 · stoch_k():82 · williams_r():89 · cci():96 · mfi():104 · macd():114 · atr():120 · boll_pctb():128 · relvol():135 · pct_ret():140 · _bench_rs():144 · _const():152 · find_indicators():236 · fmt_ind_value():264
- L280 KOŞUL MOTORU: suggested_condition():312 · normalize_conds():317 · cond_text():342 · needed():347 · compute_series():356 · _rhs():369 · eval_series():375 · eval_last():398
- L424 SWING TARAYICI: classify_setup():431 · trade_levels():449 · _score():478 · scan():488
- L530 PİYASA REJİMİ: market_regime():532 · _extra_need():584 · describe():593 · _bt_finish():622 · backtest():671 · wavetrend():802 · nadaraya_watson():812 · pivot_points():832 · divergences():856 · ranked_sr_zones():892 · bollinger():950 · stoch():958 · adx():968 · supertrend():982 · vidya():1009 · volatility_stop():1050 · obv():1078
- L1085 Formasyon tespiti — klasik grafik formasyonları: _slope():1087 · chart_patterns():1096 · _f():1194 · _g_momentum():1198 · _g_form():1257 · _g_volume():1286 · _g_rr():1325 · _g_trend():1379 · _g_volat():1417 · grade():1456 · _grade_text():1498 · _fit():1542 · _state():1555 · _vol_x():1567 · _close_pos():1573 · setup_patterns():1579 · _touches():1733 · _touch_idx():1744 · _prior_trend():1755 · _st_done():1764 · _gp():1795 · _st_rect():1799 · _st_res():1854 · _seq():1910 · _st_tri():1926 · _env_line():1980 · _st_flag():1989 · _st_hs():2064 · st_patterns():2114 · st_geometry():2155
- L2168 v5.11 — mum formasyonları (bonus): candle_patterns():2178 · candles_for():2255 · candle_text():2260 · confirm_15m():2270 · swing_plan():2330 · ai_cfg():2416 · ai_regime():2427 · ai_prefilter():2449 · strat_universe():2478 · ai_evaluate():2496 · _day_chg():2555 · ai_fresh_breakout():2567 · ai_apply_15m():2578 · ai_summary():2592 · _row():2665 · _vals():2681 · _d():2695 · financials():2706 · extend_annual():2749 · cagr():2831 · yoy():2843 · sh_returns():2851 · fin_ratios():2893 · _share_chg():2923 · _money():2935 · _arrow():2946
- L2952 kalite skorları: piotroski():2953 · altman_z():2993 · consistency():3020
- L3053 değerleme: hist_eps_drop():3054 · value_path():3071 · value_sensitivity():3209 · dcf():3225 · reverse_dcf():3245 · pe_band():3267
- L3295 döngüsellik: _drawdowns():3296 · cyclicality():3321 · seasonality():3365 · _month_rets():3386 · seasonality_full():3398
- L3430 değer notu: _score_band():3436 · value_grade():3446
- L3539 grafik serileri: pe_series():3540 · underwater():3561 · altman_contrib():3567 · _med():3633 · _pctl():3638 · _last_ok():3643 · _industry_type():3650 · class_metrics():3665 · _metric_scores():3693 · classify_company():3716
- L3785 iskonto oranı: capm():3786 · wacc_calc():3792 · _shares():3801 · _method():3808 · blend():3818 · _year_end_price():3856
- L3871 1) döngüsel & emtia: normalized_earnings():3872 · pb_roe():3907 · zigzag():3939 · _fy_end():3972 · cycle_timing():3984
- L4123 2) defansif: dividend_stats():4124 · ddm_two_stage():4185 · _trend():4198 · _row_check():4207 · defensive_models():4211 · _bn():4304
- L4314 3) büyüme teknolojisi: target_margin_dcf():4315 · reverse_target_dcf():4337 · ev_sales_regression():4358 · growth_models():4384 · recurring_checks():4443
- L4462 4) sermaye yoğun & donanım: roic_series():4463 · eva_value():4471 · hist_ev_ebitda():4491 · capital_models():4500 · cyclical_checks():4604
- L4632 v3.7 — yarım mum hacmi · fiyat boşlukları (gap) · grafik indikatörlerinin değerlendirmesi: bar_progress():4634 · vol_ratio():4679 · price_gaps():4690 · tf_kind():4731 · _ib_row():4740 · _slope_word():4744 · _ma_row():4752 · _rsi_row():4770 · _macd_row():4787 · _stoch_row():4805 · _boll_row():4821 · _dir_row():4846 · _adx_row():4861 · _vol_row():4874 · _atr_row():4890 · _wt_row():4902 · _nw_row():4918 · _zones_row():4934 · _div_row():4961 · _vwap_row():4976 · indicator_board():5003
- L5103 v3.8 — Çeyrek çeyrek patika: raporlanan / analist / model (yıllık tahminden dağıtılan): _q_ends():5108 · _spread():5113 · merge_quarters():5135 · quarter_path():5168
- L5304 v3.9 — Mali yıl → çeyrek finansallar (SEC dönemlerinden ya da Yahoo çeyreklerinden): _ts():5310 · sec_fy_ends():5319 · fiscal_quarters():5343 · _med_d():5515 · hist_rev_drop():5520 · hist_cagr():5531 · driver_hist():5539 · driver_trough():5631 · driver_margin_defaults():5639 · driver_defaults():5651 · driver_path():5677 · driver_sensitivity():5872 · setup_geometry():5898 · order_blocks():5974 · volume_spikes():6063 · bot_cfg():6138 · bot_signal_ai():6159 · bot_signal_filter():6203 · bot_slot():6225 · pair_slot():6233 · bot_size():6240 · bot_manage():6261 · ichi_bot_params():6414 · ichi_market_params():6419 · ichi_market_name():6428 · strat_params():6440 · strat_info():6477
- L6661 Doppelter Donchian: donchian_series():6662 · donchian_sim():6688 · _vx_at():6711 · strat_donchian():6723
- L6777 Flagge nach starkem Anstieg: _flag_at():6778 · strat_flag():6816
- L6869 Ichimoku (v5.1): ichimoku_series():6870 · ichi_kumo_ages():6887 · ichi_fresh_trigger():6903 · ichi_grade():6918 · ichi_age_text():6930 · _ichi_ok():6942 · _ichi_trend_ok():6952 · _ichi_bounce():6964 · _ichi_weekly_masks():6977 · _ichi_rule_masks():7000 · _ichi_rule_note():7016 · _ichi_classic():7030 · _ichi_staged_flags():7096 · _ichi_staged():7109 · strat_ichimoku():7191 · ichi_status():7219 · kijun_stop():7254 · cloud_stop():7270
- L7294 WaveTrend + Nadaraya-Watson (v5.1): nw_causal():7295 · wavetrend_series():7315 · _wt_cross_up():7326 · _wt_touch():7331 · _wt_sig_at():7335 · strat_wavetrend():7350
- L7394 plan, teyitler, skor: strat_plan():7395 · _weekly():7501 · _ck():7519 · check_15m():7528 · checks_score():7539 · strat_checks():7550 · _strat_score():7824 · strat_evaluate():7828 · strat_apply_15m():7858 · strat_summary():7870 · strat_fresh():7896 · bot_signal_strat():7908 · channel_stop():7980
- L7994 grafikte çizim: _steps():7995 · strategy_geometry():8005
- L8241 backtest: describe_strategy():8247 · _bt_ichi_staged():8294 · backtest_strategy():8419 · cmf():8664 · momentum():8673 · vw_macd():8678 · div_inds():8740 · div_ind_text():8746 · div_series():8757 · div_context():8791 · _div_at():8810 · div_scan():8879 · div_signal_at():8893 · div_pack():8913 · div_targets():8935 · _div_hit_rows():8949 · strat_divergence():8962 · div_many():9049 · div_ind_stats():9078 · pair_key():9198 · pair_parse():9202 · pair_cfg():9216 · eg_pvalue():9234 · _ols():9247 · adf_t():9257 · half_life():9277 · eg_test():9292 · _pair_idx():9306 · pair_frame():9315 · pair_zscore():9327 · pair_backtest():9357 · pair_verdict():9457 · pair_analyze():9488 · pair_rank_key():9522 · pair_signal_live():9531 · rot_cfg():9593 · rot_universe():9609 · rot_frame():9622 · rot_scores():9641 · rot_pick():9677 · _month_last():9694 · _rot_risk_on():9702 · rot_backtest():9712 · rot_rank():9803 · _first_ok():9851 · _clamp():9859 · _bitem():9863 · core_inputs():9868 · _mult():9957 · core_models():9972 · _in_band():10052 · merge_methods():10056 · value_label():10078
- L10090 v5.13 — Long Term: Halbleiter (Kurs vs. Forward EPS) und Short Interest: semis_ref():10133 · yoy_weekly():10144 · _nearest():10167 · si_frame():10178 · si_kpis():10235 · _ts_naive():10271 · _split_factor():10276 · si_split_adjust():10285 · _anchor_curve():10328 · si_fill():10340
- L10426 v5.58 — Backtest-Lehren 2026/27 für Short Term (Auswertung von 11 Studien, Dez. 2026): _closes():10458 · vol_regime():10466 · session_state():10511 · _et_index():10540 · c15_timing():10548 · bt26_plan():10588 · _bt_row():10618 · bt26_apply():10622

## mock_data.py — 6.730 Zeilen · DATA_VERSION 5.63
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
- L2904 v3.3 — Finansal tablolar, analist tahminleri ve rakip listesi: _clean_stmt():2906 · get_statements():2922 · _fiscal_year0():2941 · _pct_val():2954 · get_analyst():2962 · get_dividends():3127 · _div_disk():3177 · _yh_chart_month():3208 · get_yield_px():3236 · get_risk_free():3265 · peer_group():3279 · is_cyclical_industry():3287 · peer_universe():3292 · peer_source():3318 · get_peers():3332 · usd_rate():3365 · _okv():3402 · _info_safe():3410 · _px_for():3431 · _snap_cap():3448 · _val_from_info():3460 · _val_fill():3505 · get_valuation():3590 · _val_alt():3629 · _val_empty():3681 · _val_disk():3686 · peer_refill():3709 · get_valuations():3738 · sec_ua():3788 · sec_status():3792 · _sec_down():3797 · _sec_get():3803 · sec_pack():3827 · sec_unpack():3834 · _sec_mirror():3842 · sec_mirror():3854 · _sec_cik_map():3863 · sec_cik():3878 · _sec_filings():3888 · _local():3905 · sec_parse_instance():3909 · sec_parse_labels():3949 · _humanize():3983 · _sec_label():3995 · _days():4006 · sec_revenue_breakdown():4013 · sec_kpis():4084 · _sec_folder():4148 · _sec_filing_data():4153 · get_revenue_breakdown():4180 · _rev_breakdown_direct():4199
- L4251 v3.8 — Çeyrek verileri: raporlanan çeyrekler + analistlerin çeyrek tahminleri (0q, +1q): get_quarterly():4254
- L4354 v3.9 — Analist görüşleri ve beklentiler · çeyrek finansallar (SEC companyfacts + Yahoo): get_analyst_detail():4357 · _sec_instant_series():4498 · _sec_periods():4549 · get_sec_quarterly():4563 · _sec_metric_series():4615 · _sec_facts_pack():4655 · get_av_quarterly():4720 · get_yf_quarterly_fin():4763 · _f_or_none():4817 · us_today():4822 · _nasdaq_earn_day():4826 · _finnhub_earn():4867 · earnings_week_start():4889 · get_earnings_week():4899 · _earn_scan():4918 · _yf_earn_dates():4930 · earnings_verdict():4952 · _earnings_info():4962 · get_earnings_info():5099 · uw_token():5139 · uw_status():5143 · _uw_get():5147 · get_uw_darkpool():5172 · text_sentiment():5266 · _mentions():5289 · _reddit_token():5306 · _reddit_posts():5323 · get_reddit_trending():5361 · _stocktwits():5385 · x_token():5414 · _gate_ok():5423 · _gate_fail():5428 · _gate_ok_reset():5435 · _gate_msg():5439 · _x_posts():5447 · finnhub_key():5482 · _finnhub_social():5486 · _score_posts():5538 · sentiment_label():5560 · hype_level():5566 · _social_sentiment():5581 · get_sentiment():5681 · sentiment_reset():5699 · news_text_score():5775 · news_type():5789 · _nitem():5801 · alphavantage_key():5813 · brave_key():5817 · _rss_news():5821 · _gated():5837 · _news_google():5855 · _news_yahoo():5861 · _news_sa():5866 · _news_nasdaq():5871 · _news_finnhub():5875 · _news_av():5896 · _brave_get():5930 · _brave_ts():5935 · _news_brave():5951 · _x_web():5967 · _sec_8k():5991 · get_wsb_top():6037 · get_stocktwits_trending():6056 · _news_scan():6075 · _news_pulse():6118 · get_news_pulse():6162 · _rate_score():6181 · hype_index():6186 · overall_sentiment():6259 · get_market_pulse():6274 · market_pulse_reset():6293 · _sec_ttm():6311 · _sec_annual():6351 · get_latest_basis():6365
- L6434 v5.13 — Long Term: Halbleiter-Kurse (PHLX SOX) und Short Interest (FINRA): get_semis_price():6479 · _finra_sym():6496 · finra_rows():6500 · _finra_si():6518 · get_share_profile():6548 · si_settlements():6597 · _mock_si():6612 · get_short_interest():6629 · si_schedule():6662
- L6675 v5.16 — Long Term: CBOE Volatility Index (VIX) · 1D / 5D / 1M / 6M / YTD / 1Y / 5Y / Max: _mock_vix_daily():6680 · _mock_vix_bars():6699 · get_vix():6718

## chart.py — 3.520 Zeilen · CHART_VERSION 5.63 · UI_VERSION 5.63
Chart-Komponente (pulse_chart), Browser-Sicherung (Vault), Long-Term-Grafiken
- L1 Anfang: norm_tf():61 · tf_name():68 · tf_short():72 · is_intraday():76 · interval_list():80 · _color():112 · merge_cfg():117 · _to_4h():172 · _resample():193 · _to_weekly():202 · _to_monthly():206 · norm_lb():236 · lb_days():240 · _intraday_period():250 · lookback_start():260 · visible_bars():276 · chart_data():290 · lookback_note():317 · _ser():337 · build_payload():350 · key_zones():445 · data_token():466 · frontend_version():481 · _component():493 · missing_frontend():502 · _ver_tuple():850 · _list_version():858 · list_versions():863 · _list_component():875 · list_available():903 · sortable_list():907 · _macro_html():1067 · _macro_version():1074 · macro_versions():1079 · _macro_component():1092
- L1124 v5.12 — Browser-Sicherung (localStorage): _vault_component():1166 · vault():1180
- L1195 v5.36 — Markets: mechanische 4-in-1 Weltzeituhr (London · Tokio · New York · Frankfurt): _clock_component():1815 · world_clock():1829
- L1847 v5.44 — Session & Liquidity Radar (Markets, rechte Spalte neben der ausgeklappten Uhr): _radar_component():1952 · session_radar():1966
- L1978 v5.13 — Long Term: Halbleiter-Chart (Kurs vs. Forward EPS) und Short-Interest-Chart (3 Tabs): _lt_fill():2692 · semis_html():2697 · si_html():2702 · _ms_lt():2708 · _lt_ser():2716 · vix_data():2721 · vix_html():2768 · econ_html():3366 · _nokbd_sel():3439 · macro_available():3446 · macro_map():3450 · render_chart():3460 · check_alerts():3484 · alert_text():3518

## macro.py — 1.053 Zeilen · MACRO_VERSION 5.63
Makro-Modul (pulse_macro)
- L1 Anfang: _parse_countries():277 · flag_emoji():302 · _now():315 · _num():319 · period_end():329 · period_label():357 · age_days():377 · _shift_months():387 · _get():404 · _code():423 · parse_sdmx():428 · _parse_sdmx_xml():455 · _pkey():488 · parse_imf():500 · fetch_imf():518 · parse_bis():546 · fetch_bis():578 · _oecd_pref():606 · parse_oecd():636 · _oecd_dims_from_structure():691 · _oecd_try():701 · fetch_oecd():709 · parse_wb():746 · fetch_wb():760 · merge():793 · build_payload():805 · _snap_path():852 · load_snapshot():856 · save_snapshot():865 · _count():877 · refresh():881 · _usable():928 · _set_snap():932 · _bg_refresh():938 · start_refresh():951 · get_macro():962 · is_loading():998 · reset_cache():1003 · fmt_pct():1011 · top():1015 · profile():1024 · bin_index():1040 · status_text():1047

## econ.py — 1.116 Zeilen · ECON_VERSION 5.63
Macro & Economic Data (Markets, unter der Global-Macro-Karte): FRED / OECD / IMF / ECB / Weltbank
- L1 Anfang: _s():91 · _rec():102 · _now():243 · _num():247 · _rnd():257 · _headers():261 · _get():266 · _post():277 · _note():294 · _get_retry():298 · set_keys():309 · _mdate():321 · _period_to_date():325 · _sdmx_rows():337 · _series():349 · _is_quarterly():355 · parse_oecd():367 · fetch_oecd():402 · parse_oecd_q():443 · parse_bls():482 · parse_dbnomics():507 · fetch_bls():527 · parse_bea():555 · fetch_bea():582 · parse_gh():604 · fetch_gh():626 · _wb_rows():646 · parse_wb_latest():654 · parse_wb_gold():669 · fetch_wb():692 · fetch_ecb():710 · _gidx():732 · _qidx():736 · transform():740 · encode():764 · _raw_of():776 · resolve():797 · _cinfo():825 · _g20():830 · xbars():834 · _qlab():874 · heat():878 · meta():903 · build_payload():908 · _snap_path():953 · load_snapshot():957 · save_snapshot():966 · _usable():978 · refresh():982 · _set_snap():1024 · _bg_refresh():1030 · start_refresh():1043 · _due():1053 · get_econ():1066 · is_loading():1108 · reset_cache():1113

## worker.py — 150 Zeilen · WORKER_VERSION 5.63
24/7-Worker für einen PC / VPS (Shared mode)
- L1 Anfang: _load_secrets():42 · configure():63 · status_line():88 · main():97

## broker.py — 251 Zeilen · BROKER_VERSION 5.63
Broker-Anbindung
- L1 Anfang: cfg():34 · enabled():53 · kill_switch():58 · ib_contract_spec():62 · _log():76 · _count_ok():86 · _ib():97 · _ib_place():116 · mirror():131 · read_summary():183 · _write_status():202 · _status_loop():216 · install():240

## ai_help.py — 471 Zeilen · AI_VERSION 5.63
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

