####################################################################################
# This function is meant to be a (hopefully) accessible generic bootstrap function #
# that can be implemented for any system of ordinary differential equations. It    #
# should be noted that you, as the user, will need to provide several things:      #
#                                                                                  #
# REQUIREMENTS:    1. ODE model (You need to pre-specify your ODE model)           #
#                                                                                  #
#                  2. This function works under the assumption that time           #
#                     is a component of your ODE model (i.e., time series          #
#                     data), so this will only work for time series data.          #
#                                                                                  #
#                  3. If you are working with multiple datasets or groups          #
#                     (such as group A vs group B vs group C, etc.), then          #
#                     you need to pre-separate your full dataframe into            #
#                     the appropriate groups (so that each group is its own        #
#                     dataframe).                                                  #
#                                                                                  #
#                  4. Initial conditions for all equations in ODE model            #
#                                                                                  #
#                  5. Order of observed data fed into model MUST match the         #
#                     order of the ODE equations.                                  #
#                     NOTE: ODE equations with NO data should be at the end        #
#                           of your ODE model                                      #
####################################################################################

# ---------------------------------------------------------------------------------#

############################
# Required python packages #
############################

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import odeint, solve_ivp
from scipy.optimize import differential_evolution
from collections import Counter
from joblib import Parallel, delayed
import os
from functools import partial

# ---------------------------------------------------------------------------------#

############################################################
# Pulling necessary time-series information for ODE solver #
############################################################

# df -> user's dataframe
# time_column -> name of the column containing the time-series information

def timeseries_pull(df, time_columns):

    # This raises an error if the column(s) with the timepoints is not passed to the function as a list
    if not isinstance(time_columns, list):
        raise TypeError(f"{time_columns} needs to be passed as a list, even if there is only one time column. For example:\n "
                        "One time -> ['Time A'] \n" 
                        "More than one time -> ['Time A', 'Time B', etc.]")

    # These two lines are pulling out all instances of the time data (sampleTimes) and the unique timepoints (uniqueTimes)
    sampleTimes = [df[col].dropna().values.astype(float) for col in time_columns]
    uniqueTimes = [np.unique(col) for col in sampleTimes]

    # These lines return sampleTimes and uniqueTimes as a single value rather than a list within a list when only one time column is entered
    if len(time_columns) == 1:
        return sampleTimes[0], uniqueTimes[0]

    return sampleTimes, uniqueTimes

# ---------------------------------------------------------------------------------#

###########################################
# Pulling observation data for ODE solver #
###########################################

# df -> user's dataframe
# data_columns -> list (in the form ["Variable A", "Variable B", etc.]) of column name(s) containing observed data

def observedData_pull(df, data_columns):

    # This raises an arror if the column(s) with the observed data is not passed to the function as a list
    if not isinstance(data_columns, list):
        raise TypeError(f"{data_columns} needs to be passed as a list, even if there is only one observed data column. For example:\n "
                        "One variable -> ['Variable A'] \n" 
                        "More than one variable -> ['Variable A', 'Variable B', etc.]")

    # This raises an error if the column name(s) with the observed data is not specified correctly
    for col in data_columns:
        if col not in df.columns:
            raise ValueError(f"The column name '{col}' isn't recognized... most likely because it does not match what you have in your dataframe. Double-check the name of the column(s) containing the observed data :)")

    # This line puts all extracted columns into a dictionary that we can later iterate through (to keep things generic)
    obs_data = [df[col].dropna().values.astype(float) for col in data_columns]

    return obs_data

# ---------------------------------------------------------------------------------#

########################################
# Defining cost function for ODE model #
########################################

# params -> List of parameter names user wants to estimate
# params_trans -> List of transformations user may want to apply to parameters
#                 NOTE: Order of parameter transformations needs to match parameter
#                       order specified in 'params'
# ODE_model -> User specified ODE model
# init_cond -> List of initial conditions
# obs_data -> List of observed data names
# sample_times -> List of all sample time points
# unique_times -> List of all unique time points

def CostFunction(params, ODE_model, init_cond, obs_data, sample_times, unique_times, obs_idx=None, error_types=None, ic_idx=None, params_trans=None, ODE_names=None, return_all=False, sparsity_map=None):

    # Added April 27, 2026
    # Rounding  to discretize parameters proposed by DE
    step = 1e-3
    params = step * np.round(np.asarray(params, dtype=float) / step)

    # These lines default transformation to be linear unless specified otherwise by the user
    if params_trans is None:
        params_trans = ["linear"] * len(params)

    # These lines undo log_10 transformations if specified by the user, otherwise, the original parameter remains unchanged (linear line)
        
    # This line creates an empty list to store un-transformed/original parameters
    transformed_params = []

    # This for loop works through parameters specified by user to undo log_10 transforms or leave parameters unchanged (as specified by the user).
    # Specification for transformations, or lack thereof, should be entered as a list: params_trans = ['linear', 'log10', 'log10', 'linear', etc.]
    # NOTE: Parameter transformation specifications must match the exact order parameters are specified in. So, if you have parameters a, b, c, and d,
    #       you enter the parameters as params = ['a', 'b', 'c', 'd'], and you log-transformed b and c, then you would need to specify the
    #       order for params_trans as: params_trans = ['linear', 'log10', 'log10', 'linear'] to un-log transform b and c for the ODE solver.
    for parameters, rule in zip(params, params_trans):
        if rule == "linear":
            transformed_params.append(parameters)
        elif rule == "log10":
            transformed_params.append(10**parameters)
        else:
            raise ValueError(f"In your transform list '{rule}', you entered a transform that is not supported, or you misspecified a transform that is supported. The only transforms supported at this time are 'linear' (which leaves your parameter unchanged) or 'log10' (which un-logs a parameter you might have had on the log10 scale). Also, since you are getting this error, double-check that the parameter order you specified matches the same transform order you need :)")

    # These lines set up the ability to estimated any initial conditions indicated by ic_idx
    # This line creates an empty list for ic_idx so there are no errors thrown if you aren't estimating any initial conditions
    if ic_idx is None:
        ic_idx = []

    # This line counts how many initial conditions are being estimated
    n_ic = len(ic_idx)

    # This line makes it so initial conditions that are being estimated can be updated, or, remain fixed if not being estimated
    init_cond_use = list(init_cond)

    # This line replaces the specified initial conditions with estimated values
    for j, state_index in enumerate(ic_idx):
        init_cond_use[state_index] = transformed_params[j]

    # This line keeps the parameters to be estimated separate from the initial conditions being estimated
    ode_params = transformed_params[n_ic:]
    
    # This line sets the initial time point to be 0
    t0 = 0

    # This line gets all unique times from the sample times into a list and makes it so sample_times aligns correctly with the appropriate obs_data
    t_ode = np.sort(np.unique(np.concatenate(sample_times)))

    # This line makes sure that 0 is the initial starting time if not included in data, and solves the initial value problem using this initial time
    if not np.any(np.isclose(t_ode, t0)):
        t_ode = np.sort(np.append(t_ode, t0))
    
    # This line solves your ODE system (ORIGINAL---Don't delete)
    #ODEsolution = odeint(ODE_model, init_cond_use, t_ode, args=tuple(ode_params))

    # Trying BDF method per Benjamin's recommendation
    bdf_sol = solve_ivp(fun=lambda t, y: ODE_model(y, t, *ode_params),
                            t_span=(t_ode[0], t_ode[-1]),
                            y0=init_cond_use,
                            t_eval=t_ode,
                            method="BDF",
                            jac_sparsity=sparsity_map,
                            rtol=1e-4,
                            atol=1e-6)

    # Penalty term
    if not bdf_sol.success or (not np.all(np.isfinite(bdf_sol.y))):
        return 1e300

    # Ensures BDF output is correct shape and dimensions for rest of code to run
    ODEsolution = bdf_sol.y.T

    # This line ensures that, if the system has observed variables for all ODEs, then the code can just index through the length of the obs_data list
    if obs_idx is None:
        obs_idx = list(range(len(obs_data)))

    # Error check!
    # This line makes sure that, if observed variables are missing, the length of the obs_idx argument matches the length of the obs_data list
    if len(obs_idx) != len(obs_data):
        raise ValueError("obs_idx should match obs_data in length :)")

    # This line calculates the number of ODE solutions present WITH data
    n_obs_ODE = len(obs_data)
    
    # This line works through the solved ODE equations and pulls the solutions for each equation
    # NOTE: The order of your solutions for your system of equations will match the same exact order of returned equations specifed in your model (ODE_model)
    ODE_outputs = [dict(zip(t_ode, ODEsolution[:, idx])) for idx in obs_idx]

    # This line maps the model predictions to the correct sample times
    map_obs_data = []
    for i in range(n_obs_ODE):
        mapped = np.array([ODE_outputs[i][time] for time in sample_times[i]])
        map_obs_data.append(mapped)

    # This line counts how many of each unique time point you have
    timeFreqs = []
    for i in range(n_obs_ODE):
        freq = Counter(sample_times[i])
        timeFreqs.append(freq)

    # This line counts the number of sample times for each unique time so the correct RMSLE is calculated using the right days
    mapTimeFreqs = [np.array([timeFreqs[i][time] for time in sample_times[i]]) for i in range(n_obs_ODE)]

    # This line adds a small epsilon so that log_10(0) isn't an issue
    eps = 1e-8

    # This line ensures mapped ODE outputs aren't log_10(0)
    map_obs_data = [np.maximum(map_obs_data[i], eps) for i in range(n_obs_ODE)]

    if error_types is None:
        error_types = ["log10"] * n_obs_ODE

    # This line calculates all individual RMSLE (root mean squared log error) for each ODE solution
    RMSLEs = []
    for i in range(n_obs_ODE):

        if error_types[i] == "log10":
            # EVENTUALLY ADD LOGIC STATEMENTS SO USERS CAN SELECT DIFFERENT ERROR FUNCTIONS
            rmsle_i = np.sqrt(np.sum((np.log10(map_obs_data[i]+eps) - np.log10(obs_data[i]+eps))**2 / mapTimeFreqs[i]))

        elif error_types[i] == "linear":
            # EVENTUALLY ADD LOGIC STATEMENTS SO USERS CAN SELECT DIFFERENT ERROR FUNCTIONS
            rmsle_i = np.sqrt(np.sum((map_obs_data[i] - obs_data[i])**2 / mapTimeFreqs[i]))

        elif error_types[i] == "huberlog":
            rmsle_i = np.sum(np.where(np.log10(map_obs_data[i]+eps) - np.log10(obs_data[i]+eps) <= delta,
                                     0.5 * (np.log10(map_obs_data[i]+eps) - np.log10(obs_data[i]+eps))**2,
                                     delta * ((np.log10(map_obs_data[i]+eps) - np.log10(obs_data[i]+eps)) - (0.5 * np.log10(map_obs_data[i]+eps) - np.log10(obs_data[i]+eps))))) / mapTimeFreqs[i]
        
        #elif error_types[i] == "huberlinear":
        #    rmsle_i = np.sum(np.where((map_obs_data[i] - obs_data[i]) <= delta,
        #                             0.5 * (map_obs_data[i] - obs_data[i])**2,
        #                             )) / mapTimeFreqs[i]
        
        RMSLEs.append(rmsle_i)

    Total_RMSLE = sum(RMSLEs)
    
    if return_all:

        # Optional argument to append ODE equation label to corresponding RMSLE
        if ODE_names is not None:
            if len(ODE_names) != n_obs_ODE:
                raise ValueError("The number of ODE equations/names entered in ODE_names needs to match the number of ODE outputs your ODE_model returns (so maybe double-check your list of ODE_names) :)")
            
            else:
                RMSLEs_results = {f"{ODE_eq}": rmsle_i for ODE_eq, rmsle_i in zip(ODE_names, RMSLEs)}
        else:
            RMSLEs_results = RMSLEs
        
        return Total_RMSLE, RMSLEs_results
        
    return Total_RMSLE

# ---------------------------------------------------------------------------------#

####################################################
# Defining bootstrap function to decrease run-time #
####################################################

def boot_run(b, ODE_model, init_cond, obs_data, sample_times, unique_times, obs_idx, error_types, ic_idx, bounds, maxiter, tol, rmsle_return, ODE_names, params_trans, n_work, sparsity_map):

    # These lines create empty lists to store the bootstrap samples in for running in DE
    obs_b = []
    sampleTime_b = []
    uniqueTime_b = []

    # This for loop creates a bootstrapped sample to then run through DE
    for obs_i, sample_i, unique_i in zip(obs_data, sample_times, unique_times):

        # These lines reshape the data so that bootstrapped samples can be taken from the 
        obs_i = np.asarray(obs_i).reshape(-1)
        sample_i = np.asarray(sample_i).reshape(-1)      
        unique_i = np.asarray(unique_i).reshape(-1) 
                
        obs_boot_i = np.array([np.random.choice(obs_i[sample_i == t_i], size=1) for t_i in unique_i]).flatten()

        obs_b.append(obs_boot_i)
        sampleTime_b.append(unique_i)
        uniqueTime_b.append(unique_i)
    
    # This line runs the bootstraps through Differential Evolution
    # ORIGINAL---DO NOT DELETE
    #optimized_b = differential_evolution(
    #    lambda params: CostFunction(params, ODE_model, init_cond,
    #                                obs_b, sampleTime_b, uniqueTime_b, obs_idx, ic_idx,
    #                                params_trans, ODE_names, return_all=False),
    #    bounds=bounds,
    #    maxiter=maxiter,
    #    tol=tol,
    #    workers=n_work)

    optimized_b = differential_evolution(
        partial(CostFunction,
                ODE_model=ODE_model,
                init_cond=init_cond,
                obs_data=obs_b,
                sample_times=sampleTime_b,
                unique_times=uniqueTime_b,
                obs_idx=obs_idx,
                error_types=error_types,
                ic_idx=ic_idx,
                params_trans=params_trans,
                ODE_names=ODE_names,
                sparsity_map=sparsity_map,
                return_all=False),
        bounds=bounds,
        maxiter=maxiter,
        tol=tol,
        workers=1,
        updating="deferred")
    

    return optimized_b.x

# ---------------------------------------------------------------------------------#

#####################################################################
# Defining differential evolution run for full datset and bootstrap #
#####################################################################

def DE_Generalized(ODE_model, init_cond, obs_data, sample_times, unique_times, bounds, n_boot=0, n_jobs=1, obs_idx=None, error_types=None, ic_idx=None, params_trans=None, rmsle_return=False, maxiter=10000, tol=1e-5, plot_cost_hist=True, ODE_names=None, show_usage=False, n_work=1, sparsity_map=None):

    # These lines provide error checks
    # init_cond, obs_data, sample_times, unique_times, and bounds need to be passed as lists
    if not isinstance(init_cond, list):
        raise TypeError(f"{init_cond} needs to be passed as a list, even if there is only one initial condition. For example:\n "
                        "One initial condition -> ['Initial Condition 1'] \n" 
                        "More than one initial condition -> ['Initial Condition 1', 'Initial Condition 2', etc.]")

    if not isinstance(obs_data, list):
        raise TypeError(f"{obs_data} needs to be passed as a list, even if there is only one observed data column. For example:\n "
                        "One variable -> ['Variable A'] \n" 
                        "More than one variable -> ['Variable A', 'Variable B', etc.]")

    if not isinstance(sample_times, list):
        raise TypeError(f"{sample_times} needs to be passed as a list, even if there is only one sample time column. For example:\n "
                        "Sample times for one variable -> ['Sample Times for A'] \n" 
                        "Sample times for more than one variable -> ['Sample Times for A', 'Sample Times for B', etc.]")

    if not isinstance(unique_times, list):
        raise TypeError(f"{unique_times} needs to be passed as a list, even if there is only one unique time column. For example:\n "
                        "Unique times for one variable -> ['Unique Times for A'] \n" 
                        "Unique times for more than one variable -> ['Unique Times for A', 'Unique Times for B', etc.]")

    if not isinstance(bounds, list):
        raise TypeError(f"{bounds} needs to be passed as a list, even if there is only one parameter bound. For example:\n "
                        "Parameter bounds for one parameter -> [Parameter A Bounds] \n" 
                        "Parameter bounds for multiple parameters -> [Parameter A Bounds, Parameter B Bounds, etc.]")

    # These lines create a function to store the cost history of each full model (not the bootstrap models)
    # This line creates an empty list to store the cost history
    cost_hist_full = []

    # Iteration tracker (added April 22, 2026)
    print_every = 100
    maxiter_local = maxiter
    iteration_counter = {'Iteration': 0}

    # This line defines the function to pull out the cost history for graphing
    def cost_record_full(xk, convergence):

        iteration_counter['Iteration'] += 1
        i = iteration_counter['Iteration']
        
        full_cost = CostFunction(xk, ODE_model, init_cond,
                                 obs_data, sample_times, unique_times, obs_idx, error_types, ic_idx, params_trans,
                                 ODE_names, return_all=False, sparsity_map=sparsity_map)
        cost_hist_full.append(full_cost)

        if (i == 1) or (i % print_every == 0) or (i == maxiter_local):
            remaining = maxiter_local - i
            print(f"Iteration {i}/{maxiter_local} | "
                  f"Remaining: {remaining} | "
                  f"Cost: {full_cost:.6e}")
        
        return False
    
    # This line runs the full data set through Differential Evolution
    # ORIGINAL---DO NOT DELETE
    #optimized_full = differential_evolution(
    #    lambda params: CostFunction(params, ODE_model, init_cond,
    #                                obs_data, sample_times, unique_times,
    #                                obs_idx, ic_idx, params_trans,
    #                                ODE_names, return_all=False),
    #    bounds=bounds,
    #    maxiter=maxiter,
    #    tol=tol,
    #    workers=n_work,
    #    callback=cost_record_full)

    optimized_full = differential_evolution(
        partial(CostFunction,
                ODE_model=ODE_model,
                init_cond=init_cond,                 
                obs_data=obs_data,
                sample_times=sample_times,
                unique_times=unique_times,          
                obs_idx=obs_idx,
                error_types=error_types,
                ic_idx=ic_idx,
                params_trans=params_trans,
                ODE_names=ODE_names,
                sparsity_map=sparsity_map,
                return_all=False),
        bounds=bounds,
        maxiter=maxiter,
        tol=tol,
        workers=n_work,
        updating="deferred",
        callback=cost_record_full)

    # This line pulls out the optimized parameters
    optParams_full = optimized_full.x

    # This line calls the CostFunction (defined above) and pulls out the total and individual RMSLEs
    RMSLE_Results = CostFunction(optParams_full,ODE_model, init_cond,
                                 obs_data, sample_times, unique_times, obs_idx, error_types, ic_idx,
                                 params_trans, ODE_names, return_all=rmsle_return, sparsity_map=sparsity_map)

    # These lines either return both the total and individual RMSLEs or just the total RMSLE depending on what the user specified
    if rmsle_return:
        Total_RMSLE_Full, RMSLEs_Full = RMSLE_Results
    else:
        Total_RMSLE_Full = RMSLE_Results
        RMSLEs_Full = None

    # This line provides a usage guide for calling the correct results for future graphing and analysis
    if show_usage:
        print("\n" + "="*60)
        print("Guide to Pulling Individual Results from `DE_Generalized`")
        print("="*60)

        print("\nOrder of outputs corresponds to order of ODE equations in ODE_model and order of parameter bounds entered:")

        if rmsle_return:
            if n_boot == 0:
                print("\nOptimal Parameters (Full Model):")
                print("  results[0]")
    
                print("\nTotal RMSLE (Full Model):")
                print("  results[1][0]")
    
                print("\nIndividual RMSLEs by ODE (Full Model):")
                print("  results[1][1]")
            else:
                print("\nOptimal Parameters (Full Model):")
                print("  results[0]")
    
                print("\nTotal RMSLE (Full Model):")
                print("  results[1][0]")
    
                print("\nIndividual RMSLEs by ODE (Full Model):")
                print("  results[1][1]")
                
                print("\nOptimal Parameters (Bootstrap):")
                print("  results[2]")
    
                print("\nTotal RMSLE (Bootstrap):")
                print("  results[3]")

                print("\nTotal RMSLE (Bootstrap):")
                print("  results[3]")

        else:
            if n_boot == 0:
                print("\nOptimal Parameters (Full Model):")
                print("  results[0]")
    
                print("\nTotal RMSLE (Full Model):")
                print("  results[1][0]")
    
            else:
                print("\nOptimal Parameters (Full Model):")
                print("  results[0]")
    
                print("\nTotal RMSLE (Full Model):")
                print("  results[1][0]")
                
                print("\nOptimal Parameters (Bootstrap):")
                print("  results[2]")
    
                print("\nTotal RMSLE (Bootstrap):")
                print("  results[3]")

                print("\nTotal RMSLE (Bootstrap):")
                print("  results[3]")

        print("="*60 + "\n")

    # Plotting cost histories for full model
    if plot_cost_hist:
        plt.figure(figsize=(6,4))
        plt.plot(cost_hist_full, lw=2)
        plt.xlabel('Iteration')
        plt.ylabel('Total RMSLE')
        plt.title('Cost History (Full Model)')
        plt.grid(False)
        plt.show()
        
    # This line specifies to stop and return results after running the full model if the number of bootstraps is set to 0 in the argument line
    if n_boot == 0:
        return (optParams_full, (Total_RMSLE_Full, RMSLEs_Full))
        
    else:
        # These lines set up the bootstrapping by creating empty lists and calculating the number of parameters we want to estimate
        bootstrap_loop_results = Parallel(n_jobs=n_jobs, verbose=10)(
            delayed(boot_run)(b, ODE_model, init_cond, obs_data, sample_times,
                              unique_times, obs_idx, error_types, ic_idx, bounds, maxiter, tol, rmsle_return, ODE_names, params_trans, n_work, sparsity_map)
            for b in range(n_boot))

        # These lines specify the number of parameters that are being estimated and how many bootstrap estimates of each parameter there are (for storing)
        n_params = len(bounds)
        boot_params = np.zeros((n_boot, n_params))

        # This for loop works through the bootstrap results and stores each parameter estimate from each bootstrap in the pre-defined list boot_params
        for b, params_b in enumerate(bootstrap_loop_results):
            boot_params[b, :] = params_b
            
    return (optParams_full, (Total_RMSLE_Full, RMSLEs_Full), boot_params)

# ---------------------------------------------------------------------------------#

#################################################################
# Defining full and bootstrap model outputs from DE_generalized #
#################################################################

def DE_Results(DE_output, ODE_model, init_cond, unique_times, bounds, ic_idx=None, conf_int=(2.5, 97.5), params_trans=None, param_names=None, show_usage=False, sparsity_map=None):

    # These lines pull out the optimized paramters for both the full model and the bootstraps
    optParams_full = DE_output[0]

    # These lines default transformations to be linear unless specified otherwise by the user
    if params_trans is None:
        params_trans = ["linear"] * len(optParams_full)

    # This line creates an empty list to store un-transformed/original parameters
    transformed_params_full = []
    
    # This for loop works through parameters specified by user to undo log_10 transformations or leave parameters unchanged (as specified by the user).
    # Specification for transformations, or lack thereof, should be entered as a list: params_trans = ['linear', 'log10', 'log10', 'linear', etc.]
    # NOTE: Parameter transformation specifications must match the exact order parameters are specified in. So, if you have parameters a, b, c, and d,
    #       you enter the parameters as params = ['a', 'b', 'c', 'd'], and you log-transformed b and c, then you would need to specify the
    #       order for params_trans as: params_trans = ['linear', 'log10', 'log10', 'linear'] to un-log transform b and c for the ODE solver.
    for value_full, rule in zip(optParams_full, params_trans):
        if rule == "linear":
            transformed_params_full.append(value_full)
        elif rule == "log10":
            transformed_params_full.append(10**value_full)
        else:
            raise ValueError(f"In your transform list '{rule}', you entered a transform that is not supported, or you misspecified a transform that is supported. The only transforms supported at this time are 'linear' (which leaves your parameter unchanged) or 'log10' (which un-logs a parameter you might have had on the log10 scale). Also, since you are getting this error, double-check that the parameter order you specified matches the same transform order you need :)")

    # This line puts the full model parameters into a usable form for computing fitted lines
    transformed_params_full = tuple(transformed_params_full)

    # This line creates an empty list for ic_idx so there are no errors thrown if you aren't estimating any initial conditions 
    if ic_idx is None:
        ic_idx = []

    # This line counts how many initial conditions are being estimated
    n_ic = len(ic_idx)
    
    # This line makes it so initial conditions that are being estimated can be updated, or, remain fixed if not being estimated (in the full model)
    init_cond_full = list(init_cond)

    # This line replaces the specified initial conditions with estimated values
    for j, state_index in enumerate(ic_idx):
        init_cond_full[state_index] = transformed_params_full[j]

    # This line keeps the parameters to be estimated separate from the initial conditions being estimated
    ode_params_full = transformed_params_full[n_ic:]

    # This line compute the end time from the unique time columns
    end_time = max(np.max(max_time) for max_time in unique_times)
    
    # This line creates a list of times to create the fitted line
    t_list = np.linspace(0, end_time + 3, 1000)

    # This line creates the data for the fitted line(s) of the ODE system for the full model (ORIGINAL---Don't delete)
    #ODE_full = odeint(ODE_model, init_cond_full, t_list, args=tuple(ode_params_full))

    # Attempting to use BDF to solve ODE system to decrease run-time
    sol_full = solve_ivp(fun=lambda t, y: ODE_model(y, t, *ode_params_full),
                         t_span=(t_list[0], t_list[-1]),
                         y0=init_cond_full,
                         t_eval=t_list,
                         method="BDF",
                         jac_sparsity=sparsity_map,
                         rtol=1e-4,
                         atol=1e-6)
    
    if not sol_full.success or (not np.all(np.isfinite(sol_full.y))):
        raise RuntimeError(f"BDF failed in DE_Results (full): {sol_full.message}")

    ODE_full = sol_full.y.T

    # These lines create the data for the confidence interval of the ODE system from the bootstraps
    n_ODE_sol = ODE_full.shape[1]

    # These lines transform the parameter bounds if they were put on the log-scale
    bounds_display = []
    for (lo, hi), rule in zip(bounds, params_trans):
        if rule == "linear":
            bounds_display.append((lo, hi))
        elif rule == "log10":
            bounds_display.append((10**lo, 10**hi))

    # This line makes consistent scientific notation formatting in the 'Parameter Table' output
    bounds_display_final = [f"({lo:.3e}, {hi:.3e})" for lo, hi in bounds_display]

    # This line performs a check to see if bootstrapping was done in DE_Generalized
    if not len(DE_output) > 2:

    # These lines give parameters an index name if no list of specific names was provided
        if param_names is None:
            param_names = [f"param_{i+1}" for i in range(len(params_trans))]

        # This line creates the data frame of the parameter estimates without confidence intervals when n_boot=0
        param_est_df = pd.DataFrame({"Parameter": param_names,
                                     "Estimate (Full Model)": transformed_params_full,
                                     "Lower CI": [None] * len(optParams_full),
                                     "Upper CI": [None] * len(optParams_full),
                                     "Parameter Bounds": bounds_display_final})
        
        # This line returns a dictionary without confidence interval estimates for each parameter when n_boot=0
        return {"time": t_list,
                "Full ODE Solutions": ODE_full,
                "Bootstrap ODE Solutions": None,
                "Lower CI: Fit": None,
                "Upper CI: Fit": None,
                "Full ODE Parameter Estimates": transformed_params_full,
                "Bootstrap ODE Parameter Estimates": None,
                "Lower CI: Parameters": None,
                "Upper CI: Parameters": None,
                "Parameter Table": param_est_df}

    # These lines pull out the bootstrapping results when n_boot > 0
    optParams_boot = np.asarray(DE_output[2])
    n_boot, n_params = optParams_boot.shape

    # This line creates an empty list to store parameters in (whether left as entered, or untransformed)
    transformed_params_boot = []

    # These lines loop through the parameters in the bootstrap results and untransform parameters from log scale is specified by the user earlier
    for b in range(n_boot):
        boot_param_vec = []
        for value_boot, rule in zip(optParams_boot[b], params_trans):
            if rule == "linear":
                boot_param_vec.append(value_boot)
            elif rule == "log10":
                boot_param_vec.append(10**value_boot)
            else:
                raise ValueError(f"In your transform list '{rule}', you entered a transform that is not supported, or you misspecified a transform that is supported. The only transforms supported at this time are 'linear' (which leaves your parameter unchanged) or 'log10' (which un-logs a parameter you might have had on the log10 scale). Also, since you are getting this error, double-check that the parameter order you specified matches the same transform order you need :)")
        transformed_params_boot.append(boot_param_vec)

    # This line puts the bootstrapped model parameters into a usable form for computing fitted lines and confidence intervals
    transformed_params_boot = np.asarray(transformed_params_boot)

    # This line creates an empty list to store the fitted curves from the bootstrapping
    boot_fit = np.zeros((n_boot, len(t_list), n_ODE_sol))

    # These lines compute the ODE solutions using the bootstrapped samples
    for i in range(n_boot):
        boot_params_i = transformed_params_boot[i]

        # This line makes it so initial conditions that are being estimated can be updated, or, remain fixed if not being estimated (bootstrap)
        init_cond_i = list(init_cond)

        # This line replaces the specified initial conditions with estimated values
        for j, state_index in enumerate(ic_idx):
            init_cond_i[state_index] = boot_params_i[j]

        # This line keeps the parameters to be estimated separate from the initial conditions being estimated
        ode_params_i = boot_params_i[n_ic:]

        # This line creates the data for the fitted line(s) of the ODE system for the bootstrap model
        #ORIGINAL---Don't delete
        #ODE_boot_i = odeint(ODE_model, init_cond_i, t_list, args=tuple(ode_params_i))

        # This line adds the estimated values for the boostrapped fitted curve to the empty list specified above
        #boot_fit[i] = ODE_boot_i

        sol_boot_i = solve_ivp(fun=lambda t, y: ODE_model(y, t, *ode_params_i),
                             t_span=(t_list[0], t_list[-1]),
                             y0=init_cond_i,
                             t_eval=t_list,
                             method="BDF",
                             jac_sparsity=sparsity_map,
                             rtol=1e-4,
                             atol=1e-6)

        boot_fit[i] = sol_boot_i.y.T

    # These lines compute the upper and lower bounds of the confidence interval for the fitted curve
    CI_lower = np.percentile(boot_fit, conf_int[0], axis=0)
    CI_upper = np.percentile(boot_fit, conf_int[1], axis=0)

    # These lines compute the upper and lower bounds of the confidence interval for each parameter
    CI_l_params = np.percentile(transformed_params_boot, conf_int[0], axis=0)
    CI_u_params = np.percentile(transformed_params_boot, conf_int[1], axis=0)

    # These lines print out the usage of the function in order to pull results for graphing
    if show_usage:
        print("\n" + "="*50)
        print("Guide to Pulling Individual Results from `DE_Results`")
        print("="*50)

        print("NOTE: Order of ODE solutions matches order specified by user in ODE_model")
        
        print("\nTime:")
        print("  results['time']")
        
        print("\nFull ODE Solutions:")
        print("  results['Full ODE Solutions'][:, j]")
        print("    where j = index of individual ODE solution")
        
        print("\nBootstrap ODE Solutions:")
        print("  results['Bootstrap ODE Solutions'][:, :, j]")
        print("    where j = index of individual ODE solution")
        
        print("\nLower Confidence Interval for Fit:")
        print("  results['Lower CI: Fit'][:, j]")
        print("    where j = index of individual ODE solution")
        
        print("\nUpper Confidence Interval for Fit:")
        print("  results['Upper CI: Fit'][:, j]")
        print("    where j = index of individual ODE solution")
        
        print("\nFull ODE Parameter Estimates:")
        print("  results['Full ODE Parameter Estimates']")
        print("\nBootstrap ODE Parameter Estimates:")
        print("  results['Bootstrap ODE Parameter Estimates']")
        
        print("\nLower Confidence Interval for Parameters:")
        print("  results['Lower CI: Parameters'][:, k]")
        print("    where k = index of individual parameter estimate")
        
        print("\nUpper Confidence Interval for Parameters:")
        print("  results['Upper CI: Parameters'][:, k]")
        print("    where k = index of individual parameter estimate")

        print("\n Table of Parameter Estimates and CIs:")
        print("   results['Parameter Table']")
            
        print("="*50 + "\n")

    
    # This line creates a dataframe with all of the results when n_boot > 0
    param_est_df = pd.DataFrame({"Parameter": param_names,
                                 "Estimate (Full Model)": transformed_params_full,
                                 "Lower CI": CI_l_params,
                                 "Upper CI": CI_u_params,
                                 "Parameter Bounds": bounds_display_final})

    # This returns a dictionary with the results when n_boot > 0
    return {"time": t_list,
            "Full ODE Solutions": ODE_full,
            "Bootstrap ODE Solutions": boot_fit,
            "Lower CI: Fit": CI_lower,
            "Upper CI: Fit": CI_upper,
            "Full ODE Parameter Estimates": transformed_params_full,
            "Bootstrap ODE Parameter Estimates": transformed_params_boot,
            "Lower CI: Parameters": CI_l_params,
            "Upper CI: Parameters": CI_u_params,
            "Parameter Table": param_est_df}

# ---------------------------------------------------------------------------------#

########################################
# Defining likelihood profile function #
########################################

def DE_profile_likelihood(ODE_model, init_cond, obs_data, sample_times, unique_times, bounds, n_points=100, obs_idx=None, error_types=None, ic_idx=None, params_trans=None, param_names=None, maxiter=10000, tol=1e-5, n_work=1, sparsity_map=None):

    # This line calculates the number of parameters to calculate the profile likelihoods for
    n_params = len(bounds)
    
    # These lines default transformation to be linear unless specified otherwise by the user
    if params_trans is None:
        params_trans = ["linear"] * n_params

    # These lines default the names of parameters to be numerical if a list of parameter names where not provided
    if param_names is None:
        param_names = [f"param_{i+1}" for i in range(n_params)]

    # This line creates an empty dataframe to store profile likelihood results
    pl_summary = pd.DataFrame({'Parameter': [],
                              'Value': [],
                              'Error': []})

    # These lines create the for loop to loop through each parameter, hold it as fixed, and get the profile likelihoods
    for i in range(n_params):

        # These lines create a grid of parameter values to feed into DE while one parameter remains fixed
        param_min, param_max = bounds[i]
        param_name = param_names[i]
        param_vals = np.linspace(param_min, param_max, n_points)

        # This line pulls out the parameter bounds from the original bounds provided in the argument line
        new_bounds = [bound for bound in bounds]

        # This line creates an empty list to store the errors
        errors = []

        # These lines run DE to get the profile likelihoods
        for p_val in param_vals:

            # This line fixes the parameter that the profile likelihood is being obtained for
            new_bounds[i] = p_val, p_val

            # This line calculates the solution to the ODE system with the one fixed parameter and remaining free parameters
            # ORIGINAL---DO NOT DELETE
            #optimized_pl = differential_evolution(
            #    lambda params: CostFunction(params, ODE_model, init_cond,
            #                   obs_data, sample_times, unique_times, obs_idx, ic_idx, params_trans,
            #                   return_all=False),
            #    bounds=new_bounds,
            #    maxiter=maxiter,
            #    tol=tol,
            #    workers=n_work)

            optimized_pl = differential_evolution(
                partial(CostFunction,
                        ODE_model=ODE_model,
                        init_cond=init_cond,
                        obs_data=obs_data,
                        sample_times=sample_times,
                        unique_times=unique_times,
                        obs_idx=obs_idx,
                        error_types=error_types,
                        ic_idx=ic_idx,
                        params_trans=params_trans,
                        return_all=False,
                        sparsity_map=sparsity_map),
                bounds=new_bounds,
                maxiter=maxiter,
                tol=tol,
                workers=n_work,
                updating="deferred")

            # This adds the error from the above DE run to the list for graphing later
            errors.append(optimized_pl.fun)

        # This line stores the parameter names, values, and associated errors in a dataframe for plotting the profile likelihoods
        pl_summary = pd.concat([pl_summary, pd.DataFrame({'Parameter': param_name,
                                                          'Value': param_vals,
                                                          'Error': np.array(errors)})],
                               ignore_index=True)

    return pl_summary












